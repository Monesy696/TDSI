# GEO-P02 | Correction 001: use the same native source-selection setting in both paths

Original frozen run: ec126c1fae83de9cc8e8bed60e4dfb54a35711a2.
The study driver completed, but the independent CLI audit stopped on a receipt
mismatch. This is an invalid comparison, not evidence supporting or refuting
either policy. Original raw logical output, digest and path-redacted first failing
audit status are retained in `failed/`. The detached run had not begun.
The Python binding in this environment with `OpenEx` option alone selected the
internal source even when asked for a worldfile, while the CLI configured with
`GDAL_GEOREF_SOURCES=WORLDFILE,INTERNAL` selected the registered .tfw.
A scoped native diagnostic of this exact runtime found the effective
transform changed from (945.5, 4, 1, 1205.75, .5, -3) to
(937.5, 4, 1.5, 1205.75, .5, -3) on explicitly setting that config.
This is an observed environment/API difference, not a general claim of a GDAL bug.

One bounded repair: pin the same documented GDAL config in the driver, before
opening that authorized source. No changes to arms, observations, order choices,
fixture bytes, eligibility, labels, cap, exposures or terminal metric. Re-freeze
and run both workflows and original independent auditor fresh. The separate
evaluator still sets the config in a CLI process and independently observes all held
coordinates. If still mismatched, preserve the failure and close rather than tune.
