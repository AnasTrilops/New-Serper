query_presets: dict[str, str] = {
    "Chiropractic Clinics": (
        '("chiropractic clinic" OR "chiropractor office" OR "family chiropractor" '
        'OR "sports chiropractor" OR "spine care clinic")'
    ),
    "Dental Clinics": (
        '("dental clinic" OR "dentist office" OR "family dentistry" OR "cosmetic dentist" '
        'OR "general dentist" OR "pediatric dentist")'
    ),
    "Dermatology Clinics": (
        '("dermatology clinic" OR "dermatologist office" OR "cosmetic dermatologist" '
        'OR "skin clinic" OR "laser skin clinic")'
    ),
    "Mental health Clinics": (
        '("mental health clinic" OR "behavioral health clinic" OR "psychiatric clinic" '
        'OR "counseling center" OR "therapy clinic" OR "psychologist office")'
    ),
    "Weight loss Clinics": (
        '("medical weight loss clinic" OR "weight loss clinic" OR "weight management clinic" '
        'OR "wellness center" OR "health and wellness center")'
    ),
    "Pediatrician Clinics": (
        '("pediatric clinic" OR "pediatrician office" OR "pediatric medical clinic" OR "children\'s clinic" OR "child health clinic" OR "pediatric care center" OR "pediatric healthcare clinic" OR "children\'s healthcare center" OR "pediatric primary care" OR "kids clinic" OR "infant and child clinic" OR "newborn care clinic" OR "adolescent medicine clinic" OR "pediatric group practice")'
    ),
    "Eye Care Clinics": (
        '("eye care clinic" OR "eye clinic" OR "ophthalmologist office" OR "optometrist office" OR "vision clinic" OR "vision care center" OR "eye specialist clinic" OR "retina specialist clinic" OR "cornea clinic" OR "glaucoma clinic" OR "cataract clinic" OR "LASIK clinic" OR "vision correction center" OR "eye surgery center" OR "ophthalmology clinic" OR "optical clinic")'
    ),
    "Hair Loss Clinics": (
        '("hair loss clinic" OR "hair restoration clinic" OR "hair restoration center" OR "hair transplant clinic" OR "hair replacement clinic" OR "hair regrowth clinic" OR "alopecia treatment clinic" OR "scalp treatment clinic" OR "trichology clinic" OR "hair specialist clinic" OR "hair thinning treatment clinic" OR "baldness treatment clinic" OR "PRP hair restoration clinic" OR "medical hair restoration center" OR "hair wellness clinic")'
    ),
    "Pain Management Clinics": (
        '("pain management clinic" OR "chronic pain clinic" OR "pain treatment center" OR "pain relief clinic" OR "interventional pain clinic" OR "pain therapy clinic" OR "pain medicine clinic" OR "spine pain clinic" OR "back pain clinic" OR "neck pain clinic" OR "joint pain clinic" OR "sciatica treatment clinic" OR "arthritis pain clinic" OR "migraine clinic" OR "headache clinic" OR "nerve pain clinic" OR "pain specialist clinic" OR "pain rehabilitation clinic")'
    ),
    "Women's Health Clinics": (
        '("women wellness clinic" OR "women\'s health clinic" OR "female health center" OR "hormone clinic" OR "hormone therapy clinic" OR "bioidentical hormone clinic" OR "menopause clinic" OR "perimenopause clinic" OR "PCOS treatment clinic" OR "PCOS clinic" OR "fertility clinic for women" OR "reproductive health clinic" OR "gynecology clinic" OR "OBGYN clinic" OR "pelvic health clinic" OR "breast health clinic" OR "women preventive care clinic" OR "well woman clinic")'
    ),
    "Men's Health Clinics": (
        '("men\'s health clinic" OR "male wellness clinic" OR "men\'s wellness center" OR "men\'s medical center" OR "testosterone clinic" OR "testosterone replacement therapy clinic" OR "TRT clinic" OR "low testosterone clinic" OR "ED treatment clinic" OR "erectile dysfunction clinic" OR "sexual health clinic for men" OR "male fertility clinic" OR "andrology clinic" OR "prostate health clinic" OR "men\'s hormone clinic" OR "men\'s preventive care clinic" OR "men\'s primary care clinic" OR "male health center")'
    ),
    "Addiction Treatment Centers": (
        '("addiction treatment center" OR "addiction recovery center" OR "rehab clinic" OR "rehabilitation center" OR "drug rehabilitation center" OR "drug rehab center" OR "alcohol treatment clinic" OR "alcohol rehab center" OR "detox center" OR "medical detox center" OR "substance abuse clinic" OR "substance abuse treatment center" OR "outpatient rehab clinic" OR "inpatient rehab center" OR "behavioral health addiction clinic" OR "dual diagnosis treatment center" OR "opioid treatment clinic" OR "addiction therapy center")'
    ),
    "Home Healthcare Services": (
        '("home healthcare service" OR "home nursing service" OR "home medical care" OR "in home care provider" OR "home health agency" OR "home care service" OR "home health care provider" OR "skilled nursing at home" OR "visiting nurse service" OR "home patient care service" OR "in home nursing care" OR "home caregiver service" OR "personal care at home" OR "elderly home care service" OR "senior home care provider" OR "home hospice care" OR "palliative care at home" OR "home therapy service" OR "in home physical therapy" OR "post surgery home care" OR "home rehabilitation service" OR "home health aide service" OR "private duty nursing" OR "24 hour home care service")'
    )
    
}