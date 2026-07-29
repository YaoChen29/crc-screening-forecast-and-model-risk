/* Run from the sas directory after setting CRC_PROJECT_ROOT. */
%let project_root=%sysget(CRC_PROJECT_ROOT);
proc printto log="&project_root./results/sas/run_all.log" new;
run;

%include "01_import_and_cohort.sas";
%include "02_national_design_estimate.sas";
%include "03_state_estimates.sas";
%include "04_sensitivity.sas";

proc printto;
run;

