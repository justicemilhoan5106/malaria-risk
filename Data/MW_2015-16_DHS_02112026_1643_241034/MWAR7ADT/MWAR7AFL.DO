infix using "C:\COUNTRIES\MW7A-OTHER BIOMARKER\HIV\MWAR7AFL.dct"

label variable hivclust "Cluster"
label variable hivnumb  "Household"
label variable hivline  "Line"
label variable hiv01    "Bar code"
label variable hiv02    "Lab number"
label variable hiv03    "Blood test result"
label variable hiv05    "Sample weight"
label variable hiv06    "Assay 1: Enzygnost"
label variable hiv07    "Assay 2: Murex"
label variable hiv08    "Assay 3: Inno-Lia"

#delimit ;
label define HIV03   
     0 "HIV negative"
     1 "HIV  positive"
     2 "HIV2 positive"
     3 "HIV1 & HIV2 positive"
     4 "ERROR : V-, W+, M+"
     5 "ERROR : V-, W+, M-"
     6 "ERROR : V-, W-, M+"
     7 "Indeterminate"
     9 "Inconclusive"
;
label define HIV06   
     0 "Negative"
     1 "Positive"
;
label define HIV07   
     0 "Negative"
     1 "Positive"
     9 "Test not performed"
;
label define HIV08   
     0 "Negative"
     1 "Positive"
     7 "Indeterminate"
     9 "Test not performed"
;

#delimit cr
label values hiv03    HIV03   
label values hiv06    HIV06   
label values hiv07    HIV07   
label values hiv08    HIV08   
