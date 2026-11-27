# INVALID — tool probes, not scenario data

Every capture in this directory was taken **before the target page was
verified**. They must not be cited as scenario evidence, as a positive control,
or as proof about the example list / example detail.

## What went wrong

The page state was never confirmed before sampling. A later screenshot review
(by the main session) showed the screen was a **Huawei account verifier
dialog** (dynamic verification code / recovery code, with the keyboard up) over
the home shell — not the example list.

The UI dump taken at the same time supports that: it contains only the
`QFLIJVMX` home header, the project-scope tabs, "no projects yet",
`New Project`, the 5-tab bottom bar, plus a second overlay window (clock,
network speed, battery) — the dialog layer. No example list, no example detail.

## Consequences, stated explicitly

- The `fps=0` values here prove **nothing** about the example list being idle.
- The file named `positive-control-frames-17fps.txt` (which saw `fps=1` and
  `fps=17`) is **not** a valid positive control: the app was starting or
  transitioning on an unverified page. It is retained only as a record that the
  SP_daemon frame counter *can* return non-zero, which is a property of the
  tool, not a measurement of any scenario.
- No scenario below may be marked "passed" from these files.

## Device state

No login, verification code or account input was ever attempted or entered.
Sampling stopped as soon as the mix-up was found, and the device was left as-is.

Retest only after the target page is positively identified on screen.
