/** Java-owned evidence for one rejected publication's actual grant rollback. */
import {
  ReceiverArtifact, ReceiverArtifactDescriptor, ReceiverExecutionContext, ReceiverGrantCreated,
  ReceiverGrantPorts, ReceiverGrantRecord, ReceiverRequest, ReceiverRuntimeBinding,
  ReceiverRuntimeHandle, sameBinding,
} from './shared/core/index';

type JavaToolchainRuntimeStart =
  (request: ReceiverRequest, execution: ReceiverExecutionContext) => ReceiverRuntimeHandle;

export interface JavaToolchainPublicationBridge {
  readonly grants: ReceiverGrantPorts;
  readonly wrapStartRuntime: (start: JavaToolchainRuntimeStart) => JavaToolchainRuntimeStart;
}

function sameRuntimeBinding(left: ReceiverRuntimeBinding, right: ReceiverRuntimeBinding): boolean {
  return sameBinding(left, right) && left.receiver.bundle === right.receiver.bundle &&
    left.receiver.uid === right.receiver.uid && left.receiver.token === right.receiver.token &&
    left.receiver.version === right.receiver.version;
}

function copyBinding(binding: ReceiverRuntimeBinding): ReceiverRuntimeBinding {
  const copy: ReceiverRuntimeBinding = {
    caller: { bundle: binding.caller.bundle, uid: binding.caller.uid, token: binding.caller.token },
    expectedReceiverBundle: binding.expectedReceiverBundle, sessionId: binding.sessionId,
    sessionToken: binding.sessionToken, generation: binding.generation,
    receiver: { bundle: binding.receiver.bundle, uid: binding.receiver.uid,
      token: binding.receiver.token, version: binding.receiver.version },
  };
  return copy;
}

function sameDescriptor(left: ReceiverArtifactDescriptor, right: ReceiverArtifactDescriptor): boolean {
  return left.id === right.id && left.path === right.path && left.type === right.type &&
    left.size === right.size && left.sha256 === right.sha256 && left.abi === right.abi &&
    left.runMode === right.runMode;
}

class PublicationAttempt {
  readonly binding: ReceiverRuntimeBinding;
  readonly files: readonly ReceiverArtifact[];
  readonly descriptors: ReceiverArtifactDescriptor[] = [];
  createStarted = false;
  created: ReceiverGrantCreated | null = null;
  createdAtMs = 0;
  expiresAtMs = 0;
  record: ReceiverGrantRecord | null = null;
  epoch: string | null = null;
  pendingIO = 0;
  revoked = false;
  deleted = false;
  cleanupFailed = false;
  ambiguous = false;
  rejected = false;

  constructor(binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[]) {
    this.files = files;
    this.binding = copyBinding(binding);
    for (const file of files) {
      const source = file.descriptor;
      const descriptor: ReceiverArtifactDescriptor = { id: source.id, path: source.path, type: source.type,
        size: source.size, sha256: source.sha256, abi: source.abi, runMode: source.runMode };
      this.descriptors.push(descriptor);
    }
  }

  matchesContext(binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[]): boolean {
    return this.files === files && sameRuntimeBinding(this.binding, binding);
  }

  matchesRecord(record: ReceiverGrantRecord): boolean {
    const created = this.created;
    if (created === null || !sameRuntimeBinding(this.binding, record.binding) ||
        record.id !== created.id || record.uri !== created.uri || record.size !== created.size ||
        record.sha256 !== created.sha256 || record.createdAtMs !== this.createdAtMs ||
        record.expiresAtMs !== this.expiresAtMs || record.files.length !== this.descriptors.length ||
        (this.record !== null && record.epoch !== this.epoch)) return false;
    for (let index = 0; index < this.descriptors.length; index++) {
      if (!sameDescriptor(this.descriptors[index], record.files[index])) return false;
    }
    return true;
  }

  confirmed(): boolean {
    return this.rejected && !this.ambiguous && !this.cleanupFailed && this.pendingIO === 0 && this.revoked && this.deleted &&
      this.record !== null && this.matchesRecord(this.record);
  }
}

/** Only this module can create the marker, and a receipt can be consumed once. */
class ConfirmedPublicationRollback extends Error {
  private consumed = false;
  private readonly attempt: PublicationAttempt;

  constructor(attempt: PublicationAttempt) {
    super('java_toolchain_publication_rolled_back');
    this.attempt = attempt;
  }

  consume(binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[]): boolean {
    if (this.consumed || !this.attempt.confirmed() || !this.attempt.matchesContext(binding, files)) return false;
    this.consumed = true;
    return true;
  }
}

export function isConfirmedJavaToolchainPublicationRollback(error: Error, binding: ReceiverRuntimeBinding,
    files: readonly ReceiverArtifact[]): boolean {
  return error instanceof ConfirmedPublicationRollback && error.consume(binding, files);
}

class JavaPublicationBridge implements JavaToolchainPublicationBridge {
  readonly grants: ReceiverGrantPorts;
  private readonly ports: ReceiverGrantPorts;
  private readonly attempts: PublicationAttempt[] = [];
  private readonly knownRecords = new WeakSet<ReceiverGrantRecord>();
  private pendingIO = 0;

  constructor(ports: ReceiverGrantPorts) {
    this.ports = ports;
    this.grants = {
      recover: () => this.recover(),
      create: (binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[], createdAtMs: number,
        expiresAtMs: number) => this.create(binding, files, createdAtMs, expiresAtMs),
      persist: (record: ReceiverGrantRecord) => this.persist(record),
      revoke: (record: ReceiverGrantRecord) => this.revoke(record),
      deleteOwnedData: (record: ReceiverGrantRecord) => this.deleteOwnedData(record),
    };
  }

  wrapStartRuntime(start: JavaToolchainRuntimeStart): JavaToolchainRuntimeStart {
    return (request: ReceiverRequest, execution: ReceiverExecutionContext): ReceiverRuntimeHandle => {
      const wrapped: ReceiverExecutionContext = { binding: execution.binding, projectRoot: execution.projectRoot,
        input: execution.input, deadlineMs: execution.deadlineMs, previewReady: execution.previewReady,
        publishArtifacts: (files: readonly ReceiverArtifact[]) => this.publish(execution, files) };
      // Preserve the synchronous handle and all original execution fields.
      return start(request, wrapped);
    };
  }

  private async publish(execution: ReceiverExecutionContext, files: readonly ReceiverArtifact[]): Promise<ReceiverGrantRecord> {
    const attempt = new PublicationAttempt(execution.binding, files);
    this.attempts.push(attempt);
    try {
      return await execution.publishArtifacts(files);
    } catch (error) {
      attempt.rejected = true;
      // An earlier retained grant's TTL cleanup is independent of this lease.
      if (attempt.confirmed()) throw new ConfirmedPublicationRollback(attempt);
      if (error instanceof Error) throw error;
      throw new Error('java_toolchain_publication_failed');
    } finally {
      const index = this.attempts.indexOf(attempt);
      if (index >= 0) this.attempts.splice(index, 1);
    }
  }

  private async recover(): Promise<readonly ReceiverGrantRecord[]> {
    this.pendingIO++;
    try {
      const records = await this.ports.recover();
      // Recovered/TTL identities can never provide a new attempt's receipt.
      for (const record of records) this.knownRecords.add(record);
      return records;
    } finally { this.pendingIO--; }
  }

  private async create(binding: ReceiverRuntimeBinding, files: readonly ReceiverArtifact[], createdAtMs: number,
      expiresAtMs: number): Promise<ReceiverGrantCreated> {
    const matches = this.attempts.filter((attempt: PublicationAttempt) => attempt.matchesContext(binding, files));
    let owned: PublicationAttempt | null = null;
    if (matches.length === 1 && !matches[0].createStarted && !matches[0].ambiguous) {
      owned = matches[0];
      owned.createStarted = true;
      owned.createdAtMs = createdAtMs;
      owned.expiresAtMs = expiresAtMs;
      owned.pendingIO++;
    } else {
      for (const attempt of matches) attempt.ambiguous = true;
    }
    this.pendingIO++;
    try {
      const created = await this.ports.create(binding, files, createdAtMs, expiresAtMs);
      if (owned !== null) {
        const copy: ReceiverGrantCreated = { id: created.id, uri: created.uri, size: created.size, sha256: created.sha256 };
        owned.created = copy;
      }
      return created;
    } finally {
      if (owned !== null) owned.pendingIO--;
      this.pendingIO--;
    }
  }

  private observe(record: ReceiverGrantRecord): PublicationAttempt | null {
    // Core constructs the record and clones descriptors after create returns.
    // Associate that first record by complete values, then retain its identity.
    const associated = this.attempts.find((attempt: PublicationAttempt) => attempt.record === record);
    if (associated !== undefined) {
      if (associated.matchesRecord(record)) return associated;
      associated.ambiguous = true;
      return null;
    }
    if (this.knownRecords.has(record)) return null;
    this.knownRecords.add(record);
    const matches = this.attempts.filter((attempt: PublicationAttempt) =>
      attempt.record === null && !attempt.ambiguous && attempt.matchesRecord(record));
    if (matches.length !== 1) {
      for (const attempt of matches) attempt.ambiguous = true;
      return null;
    }
    matches[0].record = record;
    matches[0].epoch = record.epoch;
    return matches[0];
  }

  private async persist(record: ReceiverGrantRecord): Promise<void> {
    const attempt = this.observe(record);
    this.pendingIO++;
    if (attempt !== null) attempt.pendingIO++;
    try { await this.ports.persist(record); } finally {
      if (attempt !== null) attempt.pendingIO--;
      this.pendingIO--;
    }
  }

  private async revoke(record: ReceiverGrantRecord): Promise<void> {
    const attempt = this.observe(record);
    this.pendingIO++;
    if (attempt !== null) attempt.pendingIO++;
    try {
      await this.ports.revoke(record);
      if (attempt !== null && attempt.matchesRecord(record)) attempt.revoked = true;
    } catch (error) {
      if (attempt !== null) attempt.cleanupFailed = true;
      if (error instanceof Error) throw error;
      throw new Error('java_toolchain_grant_revoke_failed');
    } finally {
      if (attempt !== null) attempt.pendingIO--;
      this.pendingIO--;
    }
  }

  private async deleteOwnedData(record: ReceiverGrantRecord): Promise<void> {
    const attempt = this.observe(record);
    this.pendingIO++;
    if (attempt !== null) attempt.pendingIO++;
    try {
      await this.ports.deleteOwnedData(record);
      if (attempt !== null && attempt.matchesRecord(record)) attempt.deleted = true;
    } catch (error) {
      if (attempt !== null) attempt.cleanupFailed = true;
      if (error instanceof Error) throw error;
      throw new Error('java_toolchain_grant_delete_failed');
    } finally {
      if (attempt !== null) attempt.pendingIO--;
      this.pendingIO--;
    }
  }
}

/** Both returned seams must wrap the same host's actual platform grant ports. */
export function createJavaToolchainPublicationBridge(ports: ReceiverGrantPorts): JavaToolchainPublicationBridge {
  return new JavaPublicationBridge(ports);
}
