%include "00_config.sas";

ods output Domain=outputs.state_age_gap;
proc surveymeans data=analysis.brfss_crc mean stderr clm;
  where not missing(screening_gap);
  strata _STSTR;
  cluster _PSU;
  weight _LLCPWT;
  class _STATE age_group;
  domain _STATE*age_group;
  var screening_gap;
run;
ods output close;

proc export data=outputs.state_age_gap
  outfile="&project_root./results/sas/state_age_gap.csv"
  dbms=csv replace;
run;
