infile using "C:\USERS\61097\ICF\DATA ARCHIVE - DOCUMENTS\EXPORT MENU\MW81\MWFW81FL.dct"

label variable fw101    "Fieldworker code"
label variable fw000    "Country code and phase"
label variable fw102    "Fieldworker region of residence"
label variable fw103    "Fieldworker type of place of residence"
label variable fw104    "Fieldworker age"
label variable fw105    "Fieldworker sex"
label variable fw106    "Fieldworker marital status"
label variable fw107    "Fieldworker number of living children"
label variable fw108    "Fieldworker ever had a child who died"
label variable fw109    "Highest level of school attended by fieldworker"
label variable fw110    "Highest grade/form/year at that level completed by fieldworker"
label variable fw110a   "Received clinical, medical, or laboratory training or worked in healthcare?"
label variable fw110b   "Current occupational category or qualification?"
label variable fw111    "Fieldworker religion"
label variable fw112    "Fieldworker Ethnicity"
label variable fw113a   "Chichewa"
label variable fw113b   "English"
label variable fw113c   "Yao"
label variable fw113d   "Tumbuka"
label variable fw113y   "No other language"
label variable fw114    "Fieldworker's mother tongue/native language"
label variable fw115a   "Has fieldworker ever worked on a DHS prior to this survey"
label variable fw115b   "Has fieldworker ever worked on an MIS prior to this survey"
label variable fw115c   "Has fieldworker ever worked on any other survey prior to this survey"
label variable fw116    "Was fieldworker working for implementing agency at the time employed for DHS"
label variable fw117    "Is fieldworker a permanent or temporary employee of agency"
label variable fw118    "Does fieldworker has any comments"

#delimit ;
label define FW102   
     1 "Chitipa"
     2 "Karonga"
     3 "Nkhatabay"
     4 "Rumphi"
     5 "Mzimba"
     6 "Likoma"
     7 "Mzuzu City"
     8 "Kasungu"
     9 "Nkhotakota"
    10 "Ntchisi"
    11 "Dowa"
    12 "Salima"
    13 "Lilongwe"
    14 "Mchinji"
    15 "Dedza"
    16 "Ntcheu"
    17 "Lilongwe City"
    18 "Mangochi"
    19 "Machinga"
    20 "Zomba"
    21 "Chiradzulu"
    22 "Blantyre"
    23 "Mwanza"
    24 "Thyolo"
    25 "Mulanje"
    26 "Phalombe"
    27 "Chikwawa"
    28 "Nsanje"
    29 "Balaka"
    30 "Neno"
    31 "Zomba City"
    32 "Blantyre City"
;
label define FW103   
     1 "City"
     2 "Town"
     3 "Rural"
;
label define FW105   
     1 "Male"
     2 "Female"
;
label define FW106   
     1 "Currently married"
     2 "Living with a man/woman"
     3 "Widowed"
     4 "Divorced"
     5 "Separated"
     6 "Never married or lived with a man/woman"
;
label define FW108   
     1 "Yes"
     2 "No"
;
label define FW109   
     1 "Primary"
     2 "Secondary"
     3 "Higher"
;
label define FW110   
     0 "Less than one year at level"
;
label define FW110A  
     1 "Yes"
     2 "No"
;
label define FW110B  
     1 "Medical doctor"
     2 "Assistant medical officer"
     3 "Clinical officer"
     4 "Assistant clinical officer"
     5 "Registered nurse/midwife"
     6 "Enrolled nurse/midwife"
     7 "Nurse assistant/attendant"
     8 "Laboratory scientist"
     9 "Laboratory technologist"
    10 "Laboratory technician"
    11 "Laboratory assistant"
    95 "No technical qualification"
    96 "Other"
;
label define FW111   
     1 "Catholic"
     2 "Ccap"
     3 "Anglican"
     4 "Seven days/baptist"
     5 "Pentacostal"
     6 "Other christian"
     7 "Muslim"
     8 "No religion"
     9 "Muslim"
    96 "Other"
;
label define FW112   
     1 "Chewa"
     2 "Tumbuka"
     3 "Lomwe"
     4 "Tonga"
     5 "Yao"
     6 "Sena"
     7 "Nkhonde"
     8 "Ngoni"
     9 "Mang'anja"
    96 "Other"
;
label define FW114   
     1 "Chichewa"
     2 "English"
     3 "Yao"
     4 "Tumbuka"
    96 "Other"
;
label define FW115A  
     1 "Yes"
     2 "No"
;
label define FW115B  
     1 "Yes"
     2 "No"
;
label define FW115C  
     1 "Yes"
     2 "No"
;
label define FW116   
     1 "Yes"
     2 "No"
;
label define FW117   
     1 "Permanent"
     2 "Temporary"
;
label define FW118   
     1 "Yes"
     2 "No"
;

#delimit cr
label values fw102    FW102   
label values fw103    FW103   
label values fw105    FW105   
label values fw106    FW106   
label values fw108    FW108   
label values fw109    FW109   
label values fw110    FW110   
label values fw110a   FW110A  
label values fw110b   FW110B  
label values fw111    FW111   
label values fw112    FW112   
label values fw114    FW114   
label values fw115a   FW115A  
label values fw115b   FW115B  
label values fw115c   FW115C  
label values fw116    FW116   
label values fw117    FW117   
label values fw118    FW118   
