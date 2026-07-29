%include "00_config.sas";

/* Directional survey-design sensitivity: ages 50-75 only. */
ods output OneWay=outputs.gap_age_50_75;
proc surveyfreq data=analysis.brfss_crc;
  where 50 <= _AGE80 and _AGE80 <= 75 and not missing(screening_gap);
  strata _STSTR;
  cluster _PSU;
  weight _LLCPWT;
  tables screening_gap / cl;
run;
ods output close;

