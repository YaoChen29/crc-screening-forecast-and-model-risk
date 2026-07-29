%include "00_config.sas";

/* Use the age variable distributed in the public BRFSS file. */
libname brfssxpt xport "&project_root./data/raw/LLCP2024.XPT" access=readonly;

data analysis.brfss_crc(compress=binary);
  set brfssxpt.LLCP2024(
    keep=_CRCREC3 _AGE80 _STATE _LLCPWT _STSTR _PSU
         PERSDOC3 CHECKUP1 MEDCOST1 PRIMINS2 _HLTHPL2
         SEXVAR _RACEGR3 _INCOMG1 _EDUCAG
  );
  if _STATE in (
    1,2,4,5,6,8,9,10,11,12,13,15,16,17,18,19,20,21,22,23,24,25,26,
    27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,44,45,46,47,48,
    49,50,51,53,54,55,56
  );
  if not missing(_AGE80) and 45 <= _AGE80 and _AGE80 <= 75;
  if cmiss(_LLCPWT, _STSTR, _PSU)=0;

  if 45 <= _AGE80 and _AGE80 <= 49 then age_group=1;
  else if 50 <= _AGE80 and _AGE80 <= 64 then age_group=2;
  else if 65 <= _AGE80 and _AGE80 <= 75 then age_group=3;

  if _CRCREC3=1 then screening_gap=0;
  else if _CRCREC3 in (2,3) then screening_gap=1;
  else screening_gap=.;

  if PERSDOC3 in (1,2) then has_provider=1;
  else if PERSDOC3=3 then has_provider=0;
  else has_provider=.;

  if CHECKUP1=1 then checkup_12m=1;
  else if CHECKUP1 in (2,3,4,8) then checkup_12m=0;
  else checkup_12m=.;

  if MEDCOST1=1 then cost_barrier=1;
  else if MEDCOST1=2 then cost_barrier=0;
  else cost_barrier=.;

  if _HLTHPL2=1 then insured_any=1;
  else if _HLTHPL2=2 then insured_any=0;
  else insured_any=.;

  if PRIMINS2 in (1,2) then payer_group=1;
  else if PRIMINS2 in (3,4) then payer_group=2;
  else if PRIMINS2 in (5,6) then payer_group=3;
  else if PRIMINS2 in (7,8) then payer_group=4;
  else if PRIMINS2 in (9,10) then payer_group=5;
  else if PRIMINS2=88 then payer_group=6;
  else payer_group=9;

  income_group=ifn(_INCOMG1 in (1,2,3,4,5,6,7), _INCOMG1, 9);
  education_group=ifn(_EDUCAG in (1,2,3,4), _EDUCAG, 9);
run;

proc sql;
  create table outputs.cohort_controls as
  select count(*) as cohort_rows,
         sum(not missing(screening_gap)) as valid_outcome_rows
  from analysis.brfss_crc;
quit;
