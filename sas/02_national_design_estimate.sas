%include "00_config.sas";

ods csv file="&project_root./results/sas/national_design_estimate.csv";
ods output OneWay=outputs.national_screening_gap;
proc surveyfreq data=analysis.brfss_crc;
  where not missing(screening_gap);
  strata _STSTR;
  cluster _PSU;
  weight _LLCPWT;
  tables screening_gap / cl;
  title "2024 BRFSS national screening-gap rate, age 45-75";
run;
ods output close;
ods csv close;

/* This design-based national rate/CI is reported separately from the
   Census-standardized 35.7M point estimate. State bounds are never summed
   and labeled as a national 95% confidence interval. */

