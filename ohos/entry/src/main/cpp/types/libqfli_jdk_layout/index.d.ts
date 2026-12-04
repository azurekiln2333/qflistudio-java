export interface InstalledJdkLayout {
  libraryDirectory: string;
  abi: string;
}
export function getLayout(): InstalledJdkLayout;
// startJava returns a positive, nonreused int32 invocation handle, not an OS PID.
// Poll returns null until private descendant drainage, descriptor closure and
// supervisor reaping are complete. Cancellation records intent, not completion.
export function startJava(home: string, libraries: string, cwd: string,
  input: string, output: string, error: string, args: string[]): number;
export function pollJava(handle: number): number | null;
export function cancelJava(handle: number): void;
