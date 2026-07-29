/* Public, path-parameterized SAS configuration. */
%global project_root;
%let project_root=%sysget(CRC_PROJECT_ROOT);

%macro require_root;
  %if %length(%superq(project_root))=0 %then %do;
    %put ERROR: Set the CRC_PROJECT_ROOT environment variable to the cloned repository.;
    %abort cancel;
  %end;
%mend;
%require_root;

options fmtsearch=(analysis work) mprint mlogic symbolgen;
libname analysis "&project_root./data/intermediate";
libname outputs "&project_root./results/sas";

