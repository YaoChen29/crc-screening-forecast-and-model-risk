# Release assets

The code repository keeps binary Office/PDF files out of Git history. The local release candidate
includes `CRC_Patient_Forecast_Model_v1.0.0.xlsx`, rebuilt from the locked model with corrected
versioning, `_AGE80` naming, design-CI labeling, numeric outputs, and a separate 2027 guidance
calibration overlay.

The prior English PowerPoint is not shipped in v1.0.0 because its embedded chart axis contains an
invalid value that prevents a reliable import-and-verify workflow. A future release may include a
deck only after the source chart is repaired and the full presentation passes structural and
visual QA.
