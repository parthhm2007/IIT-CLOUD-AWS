const API_BASE_URL = "https://6a15gpakhe.execute-api.ap-south-1.amazonaws.com";

const STORAGE_KEYS = {
  householdId: "bijli_household_id",
  language: "bijli_language",
  apiBaseUrl: "bijli_api_base_url",
};

const LINE_ITEM_TOLERANCE = 1.0;

const UI_TEXT = {
  en: {
    appTitle: "Bijli Bill Explainer",
    appSubtitle: "Clear electricity bill explanations in plain words",
    privacyTitle: "Privacy First — Zero Personal Data",
    privacyBody:
      "We never ask for, extract, or store your name, address, consumer number, meter number, or phone number. Only printed bill figures are used.",
    homeHeading: "Understand why your bill changed",
    homeDesc:
      "Enter your bill numbers or try our 4-month synthetic sample history to see unit changes, daily usage, and a plain breakdown.",
    btnTrySample: "Try Sample Bills (4 Months)",
    btnUploadPhoto: "Upload Bill Photo (JPEG / PNG)",
    multipageHeading: "Multi-page bill? Upload up to 3 pages (JPEG / PNG)",
    lblPage1: "Page 1",
    lblPage2: "Page 2",
    lblPage3: "Page 3",
    btnExtractPages: "Extract Bill Pages (1–3)",
    noPagesSelected: "Please choose at least 1 JPEG or PNG page first.",
    btnEnterManual: "Enter Bill Manually",
    howStep1: "Enter or upload",
    howStep2: "Review",
    howStep3: "Explain",
    samplePreviewPill: "SAMPLE",
    samplePreviewTitle: "4-Month Household Bill Totals (₹)",
    uploadHint:
      "Photos are resized locally to 1600px JPEG, kept private, and auto-deleted after 1 day. Personal details are never stored.",
    flaggedTitle: "Please verify highlighted fields",
    reviewFlaggedTitle: "Some optional fields were not detected",
    photoPreparing: "Resizing photo locally...",
    photoUploading: "Uploading photo securely...",
    photoExtracting: "Reading printed bill numbers...",
    photoInvalidType: "Please select a JPEG or PNG photo.",
    photoTooLarge: "Photo exceeds 5 MB even after resize. Please enter numbers manually.",
    photoFallback: "Could not read bill automatically. Switching to manual entry.",
    apiConfigSummary: "Backend API Connection (for deployed environment)",
    apiUrlLabel: "API Endpoint URL",
    btnSaveApiUrl: "Save API URL",
    btnBackHome: "← Back",
    manualHeading: "Enter Printed Bill Numbers",
    lblPeriodStart: "Billing Period Start *",
    lblPeriodEnd: "Billing Period End *",
    lblBillDate: "Bill Date",
    lblDueDate: "Due Date",
    lblUnits: "Units Consumed (kWh) *",
    lblTotal: "Total Payable Amount (₹) *",
    lblLineItems: "Printed Line Items (Optional)",
    lineItemsHint:
      "Add charges printed on your bill (e.g. Energy Charges, Fixed Charges, Fuel Adjustment).",
    btnAddLineItem: "+ Add Line Item",
    lblRunningSum: "Line Items Sum:",
    btnReviewBill: "Review & Confirm",
    btnBackEdit: "← Edit",
    reviewHeading: "Confirm Your Bill Numbers",
    warningTitle: "Line item sum mismatch",
    warningExact: "Line item amounts don't add up to the total. Please double-check.",
    dateWarningTitle: "Check bill dates",
    warnPeriodOrder: "Billing Period End is earlier than Billing Period Start.",
    warnBillBeforeEnd: "Bill Date is earlier than Billing Period End.",
    warnDueBeforeBill: "Due Date is earlier than Bill Date.",
    sanityWarningTitle: "Check bill values",
    warnSanityPeriod: "This billing period looks unusual. Please check the dates.",
    warnSanityDate: "This date looks unusual. Please check it.",
    warnSanityHighTotal: "This total looks high for the units used. Please check it.",
    blankPhotoFallback: "Could not read numbers from this photo. Please enter the printed figures below.",
    ignoredPrefix: "Ignored non-charge lines",
    reviewLineItemsTitle: "Line Items",
    btnConfirmSubmit: "Confirm & Explain Bill",
    btnEditAgain: "Go Back and Edit",
    btnExplainHome: "← Home",
    explainHeading: "Bill Explanation",
    lineDiffHeading: "Line Item Comparison",
    thLabel: "Charge",
    thPrev: "Previous (₹)",
    thCurr: "Current (₹)",
    thChg: "Change (₹)",
    historyHeading: "Household Bill History",
    btnAddAnother: "+ Add Another Bill",
    btnDeleteData: "Delete my data",
    confirmDeleteData: "Delete all saved bills and history for this household?",
    btnConfirmDelete: "Yes, delete everything",
    btnCancelDelete: "Cancel",
    deletedSuccess: "Your household data has been deleted.",
    metricCurrentBill: "Current Bill",
    metricPreviousBill: "Previous Bill",
    metricNetChange: "Net Change",
    metricDailyUsage: "Daily Usage",
    firstBillLabel: "First bill",
    unitsPerDayUnit: "kWh/day",
    largestChargeTitle: "Largest Printed Charge",
    largestChargeMissing: "charge breakdown not found on this bill.",
    apiNotConfigured:
      "API Endpoint URL is not configured yet. Expand 'Backend API Connection' on Home to set your deployed API URL.",
    validationMissing:
      "Please enter valid Billing Period Start, Billing Period End, Units Consumed, and Total Payable Amount.",
    validationInvalidDate: "Please enter valid YYYY-MM-DD calendar dates (no impossible dates).",
    validationDates: "Billing Period End must be on or after Billing Period Start.",
    validationLineItem: "Each line item must have a label and a non-negative amount.",
    reviewNeededPrefix: "Review needed for",
    flaggedMissingPrefix: "Missing or low-confidence fields",
    apiSaved: "API URL saved locally.",
    loading: "Loading...",
  },
  hi: {
    appTitle: "बिजली बिल एक्सप्लेनर",
    appSubtitle: "बिजली बिल की आसान और साफ जानकारी",
    privacyTitle: "गोपनीयता सबसे पहले — कोई निजी डेटा नहीं",
    privacyBody:
      "हम कभी भी आपका नाम, पता, कंज्यूमर नंबर, मीटर नंबर या फोन नंबर नहीं मांगते या सेव नहीं करते। केवल बिल के छपे अंक उपयोग होते हैं।",
    homeHeading: "जानें आपका बिल क्यों बदला",
    homeDesc:
      "अपने बिल के अंक दर्ज करें या 4 महीने का सैंपल इतिहास देखें और यूनिट बदलाव व रोज़ाना खपत समझें।",
    btnTrySample: "सैंपल बिल देखें (4 महीने)",
    btnUploadPhoto: "बिल फोटो अपलोड करें (JPEG / PNG)",
    multipageHeading: "कई पन्नों का बिल? 3 तक पेज अपलोड करें (JPEG / PNG)",
    lblPage1: "पेज 1",
    lblPage2: "पेज 2",
    lblPage3: "पेज 3",
    btnExtractPages: "बिल पेज पढ़ें (1–3)",
    noPagesSelected: "कृपया पहले कम से कम 1 JPEG या PNG पेज चुनें।",
    btnEnterManual: "बिल खुद दर्ज करें",
    howStep1: "भरें या अपलोड करें",
    howStep2: "जांचें",
    howStep3: "समझें",
    samplePreviewPill: "सैंपल",
    samplePreviewTitle: "4 महीने के घरेलू बिल का कुल योग (₹)",
    uploadHint:
      "फोटो को आपके डिवाइस पर ही 1600px JPEG में बदला जाता है, निजी रखा जाता है और 1 दिन बाद अपने आप हटा दिया जाता है।",
    flaggedTitle: "कृपया हाइलाइट किए गए फ़ील्ड जांचें",
    reviewFlaggedTitle: "कृपया हाइलाइट किए गए फ़ील्ड जांचें",
    photoPreparing: "फोटो तैयार की जा रही है...",
    photoUploading: "फोटो सुरक्षित अपलोड हो रही है...",
    photoExtracting: "बिल के छपे अंक पढ़े जा रहे हैं...",
    photoInvalidType: "कृपया केवल JPEG या PNG फोटो चुनें।",
    photoTooLarge: "रीसाइज करने के बाद भी फोटो 5 MB से बड़ी है। कृपया अंक खुद दर्ज करें।",
    photoFallback: "बिल अपने आप पढ़ा नहीं जा सका। मैनुअल एंट्री पर जा रहे हैं।",
    apiConfigSummary: "बैकएंड API कनेक्शन (डिप्लॉय किए गए सर्वर के लिए)",
    apiUrlLabel: "API एंडपॉइंट URL",
    btnSaveApiUrl: "API URL सेव करें",
    btnBackHome: "← वापस",
    manualHeading: "बिल पर छपे अंक दर्ज करें",
    lblPeriodStart: "बिल अवधि शुरू *",
    lblPeriodEnd: "बिल अवधि समाप्त *",
    lblBillDate: "बिल तारीख",
    lblDueDate: "अंतिम तारीख (Due Date)",
    lblUnits: "खर्च यूनिट (kWh) *",
    lblTotal: "कुल देय राशि (₹) *",
    lblLineItems: "बिल के हिस्से / मदें (वैकल्पिक)",
    lineItemsHint:
      "बिल पर छपे शुल्क जोड़ें (जैसे Energy Charges, Fixed Charges, Fuel Adjustment)।",
    btnAddLineItem: "+ मद जोड़ें",
    lblRunningSum: "मदों का कुल जोड़:",
    btnReviewBill: "जांचें और पुष्टि करें",
    btnBackEdit: "← बदलें",
    reviewHeading: "अपने बिल के अंक जांचें",
    warningTitle: "मदों का जोड़ कुल से अलग है",
    warningExact: "बिल की मदों का जोड़ कुल राशि के बराबर नहीं है। कृपया दोबारा जांचें।",
    dateWarningTitle: "बिल की तारीखें जांचें",
    warnPeriodOrder: "बिल अवधि समाप्त तारीख शुरू तारीख से पहले है।",
    warnBillBeforeEnd: "बिल तारीख बिल अवधि समाप्त होने से पहले है।",
    warnDueBeforeBill: "अंतिम तारीख (Due Date) बिल तारीख से पहले है।",
    sanityWarningTitle: "बिल के अंक जांचें",
    warnSanityPeriod: "यह बिलिंग अवधि असामान्य लग रही है। कृपया तारीखें जांचें।",
    warnSanityDate: "यह तारीख असामान्य लग रही है। कृपया इसे जांचें।",
    warnSanityHighTotal: "खर्च यूनिट के हिसाब से यह कुल राशि अधिक लग रही है। कृपया जांचें।",
    blankPhotoFallback: "इस फोटो से अंक पढ़े नहीं जा सके। कृपया नीचे बिल पर छपे अंक दर्ज करें।",
    ignoredPrefix: "अनदेखी की गई गैर-शुल्क पंक्तियाँ",
    reviewLineItemsTitle: "बिल की मदें",
    btnConfirmSubmit: "पुष्टि करें और बिल समझें",
    btnEditAgain: "वापस जाकर बदलें",
    btnExplainHome: "← होम",
    explainHeading: "बिल का विवरण",
    lineDiffHeading: "मदों की तुलना",
    thLabel: "शुल्क",
    thPrev: "पिछला (₹)",
    thCurr: "मौजूदा (₹)",
    thChg: "बदलाव (₹)",
    historyHeading: "घर के बिलों का इतिहास",
    btnAddAnother: "+ एक और बिल जोड़ें",
    btnDeleteData: "मेरा डेटा हटाएं",
    confirmDeleteData: "क्या आप इस घर के सभी सेव किए गए बिल और इतिहास हटाना चाहते हैं?",
    btnConfirmDelete: "हाँ, सब हटाएं",
    btnCancelDelete: "रद्द करें",
    deletedSuccess: "आपका सभी डेटा हटा दिया गया है।",
    metricCurrentBill: "मौजूदा बिल",
    metricPreviousBill: "पिछला बिल",
    metricNetChange: "कुल बदलाव",
    metricDailyUsage: "रोज़ाना खपत",
    firstBillLabel: "पहला बिल",
    unitsPerDayUnit: "यूनिट/दिन",
    largestChargeTitle: "सबसे बड़ा छपा शुल्क",
    largestChargeMissing: "इस बिल में शुल्क का विवरण नहीं मिला।",
    apiNotConfigured:
      "API एंडपॉइंट URL सेट नहीं है। होम पर 'बैकएंड API कनेक्शन' खोलकर डिप्लॉय किया हुआ API URL डालें।",
    validationMissing:
      "कृपया बिल अवधि शुरू, समाप्त, खर्च यूनिट और कुल राशि सही दर्ज करें।",
    validationInvalidDate: "कृपया सही YYYY-MM-DD कैलेंडर तारीख दर्ज करें।",
    validationDates: "बिल अवधि समाप्त की तारीख शुरू तारीख के बाद होनी चाहिए।",
    validationLineItem: "हर मद के लिए नाम और सही राशि (0 या अधिक) दर्ज करें।",
    reviewNeededPrefix: "इन फ़ील्ड की जांच करें",
    flaggedMissingPrefix: "गायब या कम-स्पष्ट फ़ील्ड",
    apiSaved: "API URL सेव हो गया।",
    loading: "लोड हो रहा है...",
  },
  mr: {
    appTitle: "वीज बिल एक्सप्लेनर",
    appSubtitle: "वीज बिलाचे सोप्या भाषेत स्पष्टीकरण",
    privacyTitle: "गोपनीयता प्रथम — कोणताही वैयक्तिक डेटा नाही",
    privacyBody:
      "आम्ही कधीही तुमचे नाव, पत्ता, ग्राहक क्रमांक, मीटर क्रमांक किंवा फोन नंबर विचारत नाही किंवा साठवत नाही. फक्त बिलावरील आकडे वापरले जातात.",
    homeHeading: "तुमचे बिल का बदलले ते समजून घ्या",
    homeDesc:
      "बिलातील आकडे स्वतः भरा किंवा 4 महिन्यांचा नमुना इतिहास पाहून युनिट बदल आणि दैनंदिन वापर समजून घ्या.",
    btnTrySample: "नमुना बिले पहा (4 महिने)",
    btnUploadPhoto: "बिलाचा फोटो अपलोड करा (JPEG / PNG)",
    multipageHeading: "अनेक पानांचे बिल? 3 पर्यंत पाने अपलोड करा (JPEG / PNG)",
    lblPage1: "पान 1",
    lblPage2: "पान 2",
    lblPage3: "पान 3",
    btnExtractPages: "बिल पाने वाचा (1–3)",
    noPagesSelected: "कृपया आधी किमान 1 JPEG किंवा PNG पान निवडा.",
    btnEnterManual: "बिल स्वतः भरा",
    howStep1: "भरा किंवा अपलोड करा",
    howStep2: "तपासा",
    howStep3: "समजून घ्या",
    samplePreviewPill: "नमुना",
    samplePreviewTitle: "4 महिन्यांच्या घरगुती बिलांची एकूण रक्कम (₹)",
    uploadHint:
      "फोटो तुमच्या डिव्हाइसवर 1600px JPEG मध्ये बदलला जातो, खाजगी ठेवला जातो आणि 1 दिवसानंतर आपोआप हटवला जातो.",
    flaggedTitle: "कृपया हायलाइट केलेले रकाने तपासा",
    reviewFlaggedTitle: "कृपया हायलाइट केलेले रकाने तपासा",
    photoPreparing: "फोटो तयार केला जात आहे...",
    photoUploading: "फोटो सुरक्षितपणे अपलोड होत आहे...",
    photoExtracting: "बिलावरील छापील आकडे वाचले जात आहेत...",
    photoInvalidType: "कृपया फक्त JPEG किंवा PNG फोटो निवडा.",
    photoTooLarge: "रीसाइज केल्यानंतरही फोटो 5 MB पेक्षा मोठा आहे. कृपया आकडे स्वतः भरा.",
    photoFallback: "बिल आपोआप वाचता आले नाही. मॅन्युअल एंट्रीकडे वळत आहोत.",
    apiConfigSummary: "बॅकएंड API जोडणी (डिप्लॉय केलेल्या सर्व्हरसाठी)",
    apiUrlLabel: "API एंडपॉइंट URL",
    btnSaveApiUrl: "API URL जतन करा",
    btnBackHome: "← मागे",
    manualHeading: "बिलावरील छापील आकडे भरा",
    lblPeriodStart: "बिल कालावधी सुरुवात *",
    lblPeriodEnd: "बिल कालावधी शेवट *",
    lblBillDate: "बिल तारीख",
    lblDueDate: "अंतिम तारीख (Due Date)",
    lblUnits: "वापरलेले युनिट्स (kWh) *",
    lblTotal: "एकूण देय रक्कम (₹) *",
    lblLineItems: "बिलातील घटक (पर्यायी)",
    lineItemsHint:
      "बिलावरील शुल्क जोडा (उदा. Energy Charges, Fixed Charges, Fuel Adjustment).",
    btnAddLineItem: "+ घटक जोडा",
    lblRunningSum: "घटकांची बेरीज:",
    btnReviewBill: "तपासा आणि पुढे जा",
    btnBackEdit: "← दुरुस्त करा",
    reviewHeading: "तुमचे बिलाचे आकडे तपासा",
    warningTitle: "घटकांची बेरीज एकूण रकमेइतकी नाही",
    warningExact: "बिलातील घटकांची बेरीज एकूण रकमेइतकी नाही. कृपया पुन्हा तपासा.",
    dateWarningTitle: "बिलाच्या तारखा तपासा",
    warnPeriodOrder: "बिल कालावधी शेवटची तारीख सुरुवातीच्या तारखेपूर्वी आहे.",
    warnBillBeforeEnd: "बिल तारीख बिल कालावधी संपण्यापूर्वीची आहे.",
    warnDueBeforeBill: "अंतिम तारीख (Due Date) बिल तारखेपूर्वीची आहे.",
    sanityWarningTitle: "बिलाचे आकडे तपासा",
    warnSanityPeriod: "हा बिल कालावधी असामान्य वाटतो. कृपया तारखा तपासा.",
    warnSanityDate: "ही तारीख असामान्य वाटते. कृपया ती तपासा.",
    warnSanityHighTotal: "वापरलेल्या युनिट्सच्या मानाने ही एकूण रक्कम जास्त वाटते. कृपया तपासा.",
    blankPhotoFallback: "या फोटोतून आकडे वाचता आले नाहीत. कृपया खाली छापील आकडे स्वतः भरा.",
    ignoredPrefix: "दुर्लक्षित केलेल्या बिगर-शुल्क ओळी",
    reviewLineItemsTitle: "बिलातील घटक",
    btnConfirmSubmit: "निश्चित करा आणि बिल समजा",
    btnEditAgain: "मागे जाऊन दुरुस्त करा",
    btnExplainHome: "← मुख्य पान",
    explainHeading: "बिलाचे स्पष्टीकरण",
    lineDiffHeading: "घटकांची तुलना",
    thLabel: "शुल्क",
    thPrev: "मागील (₹)",
    thCurr: "सध्याचे (₹)",
    thChg: "बदल (₹)",
    historyHeading: "बिलांचा इतिहास",
    btnAddAnother: "+ आणखी एक बिल जोडा",
    btnDeleteData: "माझा डेटा हटवा",
    confirmDeleteData: "या घरातील सर्व जतन केलेली बिले आणि इतिहास हटवायचा का?",
    btnConfirmDelete: "होय, सर्व हटवा",
    btnCancelDelete: "रद्द करा",
    deletedSuccess: "तुमचा सर्व डेटा हटवला गेला आहे.",
    metricCurrentBill: "सध्याचे बिल",
    metricPreviousBill: "मागील बिल",
    metricNetChange: "एकूण बदल",
    metricDailyUsage: "दैनंदिन वापर",
    firstBillLabel: "पहिले बिल",
    unitsPerDayUnit: "युनिट/दिवस",
    largestChargeTitle: "सर्वात मोठे छापील शुल्क",
    largestChargeMissing: "या बिलात शुल्काचा तपशील आढळला नाही.",
    apiNotConfigured:
      "API एंडपॉइंट URL सेट केलेला नाही. मुख्य पानावर 'बॅकएंड API जोडणी' उघडून तुमचा API URL भरा.",
    validationMissing:
      "कृपया बिल कालावधी सुरुवात, शेवट, युनिट्स आणि एकूण रक्कम योग्य भरा.",
    validationInvalidDate: "कृपया योग्य YYYY-MM-DD तारीख भरा.",
    validationDates: "बिल कालावधी शेवटची तारीख सुरुवातीच्या तारखेनंतरची असावी.",
    validationLineItem: "प्रत्येक घटकाचे नाव आणि 0 किंवा अधिक रक्कम भरा.",
    reviewNeededPrefix: "कृपया हे रकाने तपासा",
    flaggedMissingPrefix: "न सापडलेले किंवा अस्पष्ट रकाने",
    apiSaved: "API URL जतन केला आहे.",
    loading: "लोड होत आहे...",
  },
};

const state = {
  language: "en",
  householdId: "",
  sampleHouseholdId: "",
  activeHouseholdId: "",
  viewingSample: false,
  pendingDraft: null,
  flaggedFields: [],
  ignoredLabels: [],
  dateWarnings: [],
  sanityWarnings: [],
  warningFields: [],
  timelineEntries: [],
  selectedIndex: -1,
};

function generateUuid() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

function getOrCreateHouseholdId() {
  let id = localStorage.getItem(STORAGE_KEYS.householdId);
  if (!id) {
    id = generateUuid();
    localStorage.setItem(STORAGE_KEYS.householdId, id);
  }
  return id;
}

function getApiBaseUrl() {
  const saved = (localStorage.getItem(STORAGE_KEYS.apiBaseUrl) || "").trim();
  const base = saved || API_BASE_URL;
  if (!base || base === "__API_BASE_URL__") {
    return "";
  }
  return base.replace(/\/+$/, "");
}

function t(key) {
  const pack = UI_TEXT[state.language] || UI_TEXT.en;
  return pack[key] || UI_TEXT.en[key] || key;
}

function showAlert(message) {
  const el = document.getElementById("global-alert");
  if (!message) {
    el.textContent = "";
    el.classList.add("hidden");
    return;
  }
  el.textContent = message;
  el.classList.remove("hidden");
}

function showView(viewId) {
  showAlert("");
  document.querySelectorAll(".view").forEach((section) => {
    section.classList.toggle("active", section.id === viewId);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function formatAmount(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return "—";
  }
  const num = Number(val);
  return num.toLocaleString("en-IN", {
    minimumFractionDigits: Number.isInteger(num) ? 0 : 2,
    maximumFractionDigits: 2,
  });
}

function applyTranslations() {
  document.documentElement.lang = state.language;

  const textMap = {
    "app-title": "appTitle",
    "app-subtitle": "appSubtitle",
    "privacy-title": "privacyTitle",
    "privacy-body": "privacyBody",
    "home-heading": "homeHeading",
    "home-desc": "homeDesc",
    "btn-try-sample": "btnTrySample",
    "btn-upload-photo": "btnUploadPhoto",
    "multipage-heading": "multipageHeading",
    "lbl-page-1": "lblPage1",
    "lbl-page-2": "lblPage2",
    "lbl-page-3": "lblPage3",
    "btn-extract-pages": "btnExtractPages",
    "btn-enter-manual": "btnEnterManual",
    "how-step-1": "howStep1",
    "how-step-2": "howStep2",
    "how-step-3": "howStep3",
    "sample-preview-pill": "samplePreviewPill",
    "sample-preview-title": "samplePreviewTitle",
    "upload-hint": "uploadHint",
    "flagged-title": "flaggedTitle",
    "manual-date-warning-title": "dateWarningTitle",
    "manual-sanity-warning-title": "sanityWarningTitle",
    "review-date-warning-title": "dateWarningTitle",
    "review-sanity-warning-title": "sanityWarningTitle",
    "review-flagged-title": "flaggedTitle",
    "api-config-summary": "apiConfigSummary",
    "api-url-label": "apiUrlLabel",
    "btn-save-api-url": "btnSaveApiUrl",
    "btn-back-home": "btnBackHome",
    "manual-heading": "manualHeading",
    "lbl-period-start": "lblPeriodStart",
    "lbl-period-end": "lblPeriodEnd",
    "lbl-bill-date": "lblBillDate",
    "lbl-due-date": "lblDueDate",
    "lbl-units": "lblUnits",
    "lbl-total": "lblTotal",
    "lbl-line-items": "lblLineItems",
    "line-items-hint": "lineItemsHint",
    "btn-add-line-item": "btnAddLineItem",
    "lbl-running-sum": "lblRunningSum",
    "btn-review-bill": "btnReviewBill",
    "btn-back-edit": "btnBackEdit",
    "review-heading": "reviewHeading",
    "warning-title": "warningTitle",
    "review-line-items-title": "reviewLineItemsTitle",
    "btn-confirm-submit": "btnConfirmSubmit",
    "btn-edit-again": "btnEditAgain",
    "btn-explain-home": "btnExplainHome",
    "explain-heading": "explainHeading",
    "largest-charge-title": "largestChargeTitle",
    "line-diff-heading": "lineDiffHeading",
    "th-label": "thLabel",
    "th-prev": "thPrev",
    "th-curr": "thCurr",
    "th-chg": "thChg",
    "history-heading": "historyHeading",
    "btn-add-another": "btnAddAnother",
    "btn-delete-data": "btnDeleteData",
    "delete-confirm-prompt": "confirmDeleteData",
    "btn-confirm-delete": "btnConfirmDelete",
    "btn-cancel-delete": "btnCancelDelete",
  };

  Object.entries(textMap).forEach(([id, key]) => {
    const node = document.getElementById(id);
    if (node) {
      node.textContent = t(key);
    }
  });

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === state.language);
  });

  if (document.getElementById("view-manual").classList.contains("active")) {
    syncManualDateWarnings();
  }

  if (state.pendingDraft && document.getElementById("view-review").classList.contains("active")) {
    renderReviewScreen(state.pendingDraft);
  }
}

function parseStrictIsoDate(raw) {
  if (!raw || typeof raw !== "string") {
    return null;
  }
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw.trim());
  if (!m) {
    return null;
  }
  const year = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  const dt = new Date(Date.UTC(year, month - 1, day));
  if (
    dt.getUTCFullYear() !== year ||
    dt.getUTCMonth() + 1 !== month ||
    dt.getUTCDate() !== day
  ) {
    return null;
  }
  return dt.getTime();
}

function evaluateDateOrder({ periodStart, periodEnd, billDate, dueDate }) {
  const warnings = [];
  const flagged = [];
  const flag = (name) => {
    if (!flagged.includes(name)) flagged.push(name);
  };

  const ps = parseStrictIsoDate(periodStart);
  const pe = parseStrictIsoDate(periodEnd);
  const bd = billDate ? parseStrictIsoDate(billDate) : pe;
  const dd = dueDate ? parseStrictIsoDate(dueDate) : null;

  if (ps !== null && pe !== null && pe < ps) {
    warnings.push(t("warnPeriodOrder"));
    flag("periodStart");
    flag("periodEnd");
  }
  if (pe !== null && bd !== null && billDate && bd < pe) {
    warnings.push(t("warnBillBeforeEnd"));
    flag("billDate");
    flag("periodEnd");
  }
  if (dd !== null && bd !== null && dd < bd) {
    warnings.push(t("warnDueBeforeBill"));
    flag("dueDate");
    flag(billDate ? "billDate" : "periodEnd");
  }
  return { warnings, flagged };
}

function evaluateBillSanity({ periodStart, periodEnd, billDate, dueDate, unitsConsumed, totalAmountDue }) {
  const warnings = [];
  const flagged = [];
  const warn = (msg, ...fields) => {
    if (!warnings.includes(msg)) warnings.push(msg);
    fields.forEach((f) => {
      if (f && !flagged.includes(f)) flagged.push(f);
    });
  };

  const ps = parseStrictIsoDate(periodStart);
  const pe = parseStrictIsoDate(periodEnd);
  if (ps !== null && pe !== null && pe >= ps) {
    const days = Math.round((pe - ps) / 86400000) + 1;
    if (days > 62 || days < 20) {
      warn(t("warnSanityPeriod"), "periodStart", "periodEnd");
    }
  }

  const now = new Date();
  const oneYearAhead = Date.UTC(now.getUTCFullYear() + 1, now.getUTCMonth(), now.getUTCDate());
  const minDate = Date.UTC(2015, 0, 1);
  [
    ["billDate", billDate],
    ["dueDate", dueDate],
  ].forEach(([name, raw]) => {
    if (!raw) return;
    const ms = parseStrictIsoDate(raw);
    if (ms !== null && (ms < minDate || ms > oneYearAhead)) {
      warn(t("warnSanityDate"), name);
    }
  });

  if (
    unitsConsumed !== null &&
    unitsConsumed !== undefined &&
    totalAmountDue !== null &&
    totalAmountDue !== undefined &&
    !Number.isNaN(Number(unitsConsumed)) &&
    !Number.isNaN(Number(totalAmountDue))
  ) {
    if (Number(totalAmountDue) > 100 * Number(unitsConsumed)) {
      warn(t("warnSanityHighTotal"), "totalAmountDue", "unitsConsumed");
    }
  }
  return { warnings, flagged };
}

function renderExtractFlaggedBannerAndHighlights() {
  const fieldToInputId = {
    periodStart: "period-start",
    periodEnd: "period-end",
    billDate: "bill-date",
    dueDate: "due-date",
    unitsConsumed: "units-consumed",
    totalAmountDue: "total-amount",
  };
  Object.values(fieldToInputId).forEach((id) => {
    const node = document.getElementById(id);
    if (node) node.classList.remove("field-flagged");
  });
  const combined = Array.from(new Set([...state.flaggedFields, ...state.warningFields]));
  combined.forEach((name) => {
    const id = fieldToInputId[name];
    const node = id ? document.getElementById(id) : null;
    if (node) node.classList.add("field-flagged");
  });

  const banner = document.getElementById("extract-flagged-banner");
  const detail = document.getElementById("flagged-detail");
  if (!banner || !detail) return;
  if (state.flaggedFields.length > 0) {
    const allRequiredMissing =
      state.flaggedFields.includes("periodStart") &&
      state.flaggedFields.includes("periodEnd") &&
      state.flaggedFields.includes("unitsConsumed") &&
      state.flaggedFields.includes("totalAmountDue") &&
      !document.getElementById("period-start").value &&
      !document.getElementById("period-end").value &&
      !document.getElementById("units-consumed").value &&
      !document.getElementById("total-amount").value;
    detail.textContent = allRequiredMissing
      ? t("blankPhotoFallback")
      : `${t("reviewNeededPrefix")}: ${state.flaggedFields.join(", ")}.`;
    banner.classList.remove("hidden");
  } else {
    detail.textContent = "";
    banner.classList.add("hidden");
  }

  const ignoredNote = document.getElementById("extract-ignored-note");
  if (ignoredNote) {
    if (state.ignoredLabels && state.ignoredLabels.length > 0) {
      ignoredNote.textContent = `${t("ignoredPrefix")}: ${state.ignoredLabels.join(", ")}.`;
      ignoredNote.classList.remove("hidden");
    } else {
      ignoredNote.textContent = "";
      ignoredNote.classList.add("hidden");
    }
  }
}

function clearFlaggedFieldOnManualInput(fieldName) {
  if (!state.flaggedFields.includes(fieldName)) {
    return;
  }
  state.flaggedFields = state.flaggedFields.filter((f) => f !== fieldName);
  renderExtractFlaggedBannerAndHighlights();
}

function syncManualDateWarnings() {
  const periodStart = String(document.getElementById("period-start").value ?? "").trim();
  const periodEnd = String(document.getElementById("period-end").value ?? "").trim();
  const billDate = String(document.getElementById("bill-date").value ?? "").trim();
  const dueDate = String(document.getElementById("due-date").value ?? "").trim();
  const unitsRaw = String(document.getElementById("units-consumed").value ?? "").trim();
  const totalRaw = String(document.getElementById("total-amount").value ?? "").trim();

  const { warnings: dateWarnings, flagged: dateFlagged } = evaluateDateOrder({
    periodStart,
    periodEnd,
    billDate,
    dueDate,
  });
  const { warnings: sanityWarnings, flagged: sanityFlagged } = evaluateBillSanity({
    periodStart,
    periodEnd,
    billDate,
    dueDate,
    unitsConsumed: unitsRaw === "" ? null : Number(unitsRaw),
    totalAmountDue: totalRaw === "" ? null : Number(totalRaw),
  });

  state.dateWarnings = dateWarnings;
  state.sanityWarnings = sanityWarnings;
  state.warningFields = Array.from(new Set([...dateFlagged, ...sanityFlagged]));
  renderExtractFlaggedBannerAndHighlights();

  const dateBox = document.getElementById("manual-date-warning");
  const dateDetail = document.getElementById("manual-date-warning-detail");
  if (dateWarnings.length > 0) {
    dateDetail.textContent = dateWarnings.join(" ");
    dateBox.classList.remove("hidden");
  } else {
    dateDetail.textContent = "";
    dateBox.classList.add("hidden");
  }

  const sanityBox = document.getElementById("manual-sanity-warning");
  const sanityDetail = document.getElementById("manual-sanity-warning-detail");
  if (sanityBox && sanityDetail) {
    if (sanityWarnings.length > 0) {
      sanityDetail.textContent = sanityWarnings.join(" ");
      sanityBox.classList.remove("hidden");
    } else {
      sanityDetail.textContent = "";
      sanityBox.classList.add("hidden");
    }
  }
  return dateWarnings;
}

function resetManualForm() {
  ["period-start", "period-end", "bill-date", "due-date", "units-consumed", "total-amount"].forEach((id) => {
    const node = document.getElementById(id);
    if (node) node.value = "";
  });
  state.flaggedFields = [];
  state.ignoredLabels = [];
  state.warningFields = [];
  state.dateWarnings = [];
  state.sanityWarnings = [];
  clearFlaggedHighlights();
  ["manual-date-warning", "manual-sanity-warning", "extract-ignored-note"].forEach((id) => {
    const box = document.getElementById(id);
    if (box) box.classList.add("hidden");
  });
  const container = document.getElementById("line-items-container");
  if (container) {
    container.innerHTML = "";
    addLineItemRow("Energy Charges", "");
    addLineItemRow("Fixed Charges", "");
  }
  updateRunningSum();
}

function clearExplainViewDom() {
  const metrics = document.getElementById("metrics-cards");
  if (metrics) metrics.innerHTML = "";
  const headline = document.getElementById("explanation-headline");
  if (headline) headline.textContent = "";
  const points = document.getElementById("explanation-points");
  if (points) points.innerHTML = "";
  const tbody = document.getElementById("line-diff-tbody");
  if (tbody) tbody.innerHTML = "";
  const diffsCard = document.getElementById("line-item-diffs-card");
  if (diffsCard) diffsCard.classList.add("hidden");
  const historyList = document.getElementById("bill-history-list");
  if (historyList) historyList.innerHTML = "";
  const sampleBanner = document.getElementById("sample-banner");
  if (sampleBanner) sampleBanner.classList.add("hidden");
  const largestVal = document.getElementById("largest-charge-value");
  if (largestVal) largestVal.textContent = "";
}

function addLineItemRow(label = "", amount = "") {
  const container = document.getElementById("line-items-container");
  const row = document.createElement("div");
  row.className = "line-item-row";

  const labelInput = document.createElement("input");
  labelInput.type = "text";
  labelInput.className = "line-item-label";
  labelInput.placeholder = "e.g. Energy Charges";
  labelInput.value = label;
  labelInput.setAttribute("aria-label", "Line item label");

  const amountInput = document.createElement("input");
  amountInput.type = "number";
  amountInput.className = "line-item-amount";
  amountInput.step = "0.01";
  amountInput.min = "0";
  amountInput.placeholder = "₹";
  amountInput.value = amount;
  amountInput.setAttribute("aria-label", "Line item amount");

  const removeBtn = document.createElement("button");
  removeBtn.type = "button";
  removeBtn.className = "btn btn-danger-outline";
  removeBtn.textContent = "×";
  removeBtn.setAttribute("aria-label", "Remove line item");

  removeBtn.addEventListener("click", () => {
    row.remove();
    updateRunningSum();
  });

  amountInput.addEventListener("input", updateRunningSum);

  row.appendChild(labelInput);
  row.appendChild(amountInput);
  row.appendChild(removeBtn);
  container.appendChild(row);
  updateRunningSum();
}

function collectLineItems() {
  const rows = document.querySelectorAll("#line-items-container .line-item-row");
  const items = [];
  for (const row of rows) {
    const label = row.querySelector(".line-item-label").value.trim();
    const rawAmt = row.querySelector(".line-item-amount").value.trim();
    if (!label && !rawAmt) {
      continue;
    }
    const amount = Number(rawAmt);
    if (!label || rawAmt === "" || Number.isNaN(amount) || amount < 0) {
      return { error: t("validationLineItem"), items: [] };
    }
    items.push({ label, amount: Math.round(amount * 100) / 100 });
  }
  return { error: null, items };
}

function updateRunningSum() {
  const amounts = document.querySelectorAll("#line-items-container .line-item-amount");
  let sum = 0;
  amounts.forEach((input) => {
    const num = Number(input.value);
    if (!Number.isNaN(num) && num >= 0) {
      sum += num;
    }
  });
  document.getElementById("running-sum-value").textContent = `₹${sum.toFixed(2)}`;
}

function renderReviewScreen(draft) {
  const summaryList = document.getElementById("review-summary-list");
  summaryList.innerHTML = "";

  const rows = [
    [t("lblPeriodStart").replace(" *", ""), draft.periodStart],
    [t("lblPeriodEnd").replace(" *", ""), draft.periodEnd],
    [t("lblBillDate"), draft.billDate || draft.periodEnd],
    [t("lblDueDate"), draft.dueDate || "—"],
    [t("lblUnits").replace(" *", ""), `${formatAmount(draft.unitsConsumed)} kWh`],
    [t("lblTotal").replace(" *", ""), `₹${formatAmount(draft.totalAmountDue)}`],
  ];

  rows.forEach(([label, value]) => {
    const div = document.createElement("div");
    div.className = "review-row";
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value;
    div.appendChild(dt);
    div.appendChild(dd);
    summaryList.appendChild(div);
  });

  const lineItemsBlock = document.getElementById("review-line-items-block");
  const lineItemsList = document.getElementById("review-line-items-list");
  const warningBox = document.getElementById("review-sum-warning");
  const warningDetail = document.getElementById("warning-detail");

  lineItemsList.innerHTML = "";
  if (draft.lineItems.length > 0) {
    lineItemsBlock.classList.remove("hidden");
    let sum = 0;
    draft.lineItems.forEach((item) => {
      sum += item.amount;
      const li = document.createElement("li");
      const nameSpan = document.createElement("span");
      nameSpan.textContent = item.label;
      const amtSpan = document.createElement("strong");
      amtSpan.textContent = `₹${formatAmount(item.amount)}`;
      li.appendChild(nameSpan);
      li.appendChild(amtSpan);
      lineItemsList.appendChild(li);
    });

    const diff = Math.abs(sum - draft.totalAmountDue);
    if (diff > LINE_ITEM_TOLERANCE) {
      warningDetail.textContent = `${t("warningExact")} (Line items: ₹${formatAmount(sum)} vs Total: ₹${formatAmount(draft.totalAmountDue)})`;
      warningBox.classList.remove("hidden");
    } else {
      warningBox.classList.add("hidden");
    }
  } else {
    lineItemsBlock.classList.add("hidden");
    warningBox.classList.add("hidden");
  }

  const dateWarnBox = document.getElementById("review-date-warning");
  const dateWarnDetail = document.getElementById("review-date-warning-detail");
  const { warnings: dateWarnings } = evaluateDateOrder(draft);
  state.dateWarnings = dateWarnings;
  if (dateWarnings.length > 0) {
    dateWarnDetail.textContent = dateWarnings.join(" ");
    dateWarnBox.classList.remove("hidden");
  } else {
    dateWarnDetail.textContent = "";
    dateWarnBox.classList.add("hidden");
  }

  const sanityWarnBox = document.getElementById("review-sanity-warning");
  const sanityWarnDetail = document.getElementById("review-sanity-warning-detail");
  const { warnings: sanityWarnings } = evaluateBillSanity(draft);
  state.sanityWarnings = sanityWarnings;
  if (sanityWarnBox && sanityWarnDetail) {
    if (sanityWarnings.length > 0) {
      sanityWarnDetail.textContent = sanityWarnings.join(" ");
      sanityWarnBox.classList.remove("hidden");
    } else {
      sanityWarnDetail.textContent = "";
      sanityWarnBox.classList.add("hidden");
    }
  }

  const flaggedBox = document.getElementById("review-flagged-warning");
  const flaggedDetail = document.getElementById("review-flagged-detail");
  if (state.flaggedFields && state.flaggedFields.length > 0) {
    flaggedDetail.textContent = `${t("flaggedMissingPrefix")}: ${state.flaggedFields.join(", ")}.`;
    flaggedBox.classList.remove("hidden");
  } else {
    flaggedDetail.textContent = "";
    flaggedBox.classList.add("hidden");
  }
}

async function apiRequest(path, options = {}) {
  const baseUrl = getApiBaseUrl();
  if (!baseUrl) {
    throw new Error(t("apiNotConfigured"));
  }
  const response = await fetch(`${baseUrl}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

function renderExplanationView(index) {
  if (!state.timelineEntries.length) {
    return;
  }
  const idx = index >= 0 && index < state.timelineEntries.length
    ? index
    : state.timelineEntries.length - 1;
  state.selectedIndex = idx;

  const entry = state.timelineEntries[idx];
  const { bill, diff, explanation } = entry;

  const sampleBanner = document.getElementById("sample-banner");
  const sampleLabel = document.getElementById("sample-utility-label");
  if (bill.isSample) {
    sampleBanner.classList.remove("hidden");
    sampleLabel.textContent = bill.utilityName || "Bharat Power Distribution Ltd. (Sample)";
  } else {
    sampleBanner.classList.add("hidden");
  }

  const metricsGrid = document.getElementById("metrics-cards");
  metricsGrid.innerHTML = "";

  const prevTotalText = diff.hasPrevious ? `₹${formatAmount(diff.previousTotal)}` : t("firstBillLabel");
  let netChangeText = "—";
  let netClass = "";
  if (diff.hasPrevious && diff.totalChange !== null) {
    const chg = Number(diff.totalChange);
    const sign = chg > 0 ? "+" : chg < 0 ? "-" : "";
    netChangeText = `${sign}₹${formatAmount(Math.abs(chg))}`;
    if (chg > 0) netClass = "delta-up";
    if (chg < 0) netClass = "delta-down";
  }

  const cards = [
    { label: t("metricCurrentBill"), value: `₹${formatAmount(diff.currentTotal)}`, delta: `${formatAmount(diff.currentUnits)} kWh` },
    { label: t("metricPreviousBill"), value: prevTotalText, delta: diff.hasPrevious ? `${formatAmount(diff.previousUnits)} kWh` : "" },
    { label: t("metricNetChange"), value: netChangeText, delta: "", deltaClass: netClass },
    {
      label: t("metricDailyUsage"),
      value: diff.currentUnitsPerDay !== null ? `${Number(diff.currentUnitsPerDay).toFixed(2)}` : "—",
      delta: t("unitsPerDayUnit"),
    },
  ];

  cards.forEach((c) => {
    const card = document.createElement("div");
    card.className = "metric-card";
    const lbl = document.createElement("div");
    lbl.className = "metric-label";
    lbl.textContent = c.label;
    const val = document.createElement("div");
    val.className = `metric-value ${c.deltaClass || ""}`.trim();
    val.textContent = c.value;
    card.appendChild(lbl);
    card.appendChild(val);
    if (c.delta) {
      const sub = document.createElement("div");
      sub.className = "metric-delta";
      sub.textContent = c.delta;
      card.appendChild(sub);
    }
    metricsGrid.appendChild(card);
  });

  document.getElementById("explanation-headline").textContent = explanation.headline;
  const largestValEl = document.getElementById("largest-charge-value");
  if (largestValEl) {
    if (diff.largestCharge && diff.largestCharge.label) {
      largestValEl.textContent = `${diff.largestCharge.label}: ₹${formatAmount(diff.largestCharge.amount)}`;
    } else {
      largestValEl.textContent = t("largestChargeMissing");
    }
  }
  const pointsEl = document.getElementById("explanation-points");
  pointsEl.innerHTML = "";
  (explanation.points || []).forEach((pt) => {
    const li = document.createElement("li");
    li.textContent = pt;
    pointsEl.appendChild(li);
  });

  const diffsCard = document.getElementById("line-item-diffs-card");
  const tbody = document.getElementById("line-diff-tbody");
  tbody.innerHTML = "";
  if (diff.lineItemDiffs && diff.lineItemDiffs.length > 0) {
    diffsCard.classList.remove("hidden");
    diff.lineItemDiffs.forEach((row) => {
      const tr = document.createElement("tr");
      const chg = Number(row.changeAmount);
      const sign = chg > 0 ? "+" : chg < 0 ? "-" : "";

      const tdLabel = document.createElement("td");
      tdLabel.textContent = row.label;
      const tdPrev = document.createElement("td");
      tdPrev.textContent = formatAmount(row.previousAmount);
      const tdCurr = document.createElement("td");
      tdCurr.textContent = formatAmount(row.currentAmount);
      const tdChg = document.createElement("td");
      tdChg.textContent = `${sign}${formatAmount(Math.abs(chg))}`;
      if (chg > 0) tdChg.className = "delta-up";
      if (chg < 0) tdChg.className = "delta-down";

      tr.appendChild(tdLabel);
      tr.appendChild(tdPrev);
      tr.appendChild(tdCurr);
      tr.appendChild(tdChg);
      tbody.appendChild(tr);
    });
  } else {
    diffsCard.classList.add("hidden");
  }

  const historyList = document.getElementById("bill-history-list");
  historyList.innerHTML = "";
  state.timelineEntries.forEach((item, i) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `history-item${i === idx ? " selected" : ""}`;
    const left = document.createElement("span");
    left.textContent = `${item.bill.periodStart} → ${item.bill.periodEnd}${item.bill.isSample ? " (SAMPLE)" : ""}`;
    const right = document.createElement("strong");
    right.textContent = `₹${formatAmount(item.bill.totalAmountDue)} · ${formatAmount(item.bill.unitsConsumed)} kWh`;
    btn.appendChild(left);
    btn.appendChild(right);
    btn.addEventListener("click", () => renderExplanationView(i));
    historyList.appendChild(btn);
  });
}

async function fetchHouseholdBillsAndShow(targetBillId = null) {
  const hid = state.activeHouseholdId || state.householdId;
  const data = await apiRequest(
    `/bills/${encodeURIComponent(hid)}?lang=${encodeURIComponent(state.language)}`
  );
  state.timelineEntries = data.bills || [];
  showView("view-explain");
  let idx = state.timelineEntries.length - 1;
  if (targetBillId) {
    const matchedIdx = state.timelineEntries.findIndex(
      (entry) => entry.bill && entry.bill.billId === targetBillId
    );
    if (matchedIdx >= 0) {
      idx = matchedIdx;
    }
  }
  renderExplanationView(idx);
}

async function handleTrySample() {
  showAlert("");
  const confirmBox = document.getElementById("delete-confirm-box");
  if (confirmBox) confirmBox.classList.add("hidden");
  resetManualForm();
  const btn = document.getElementById("btn-try-sample");
  const origText = btn.textContent;
  btn.disabled = true;
  btn.textContent = t("loading");
  try {
    state.sampleHouseholdId = generateUuid();
    state.activeHouseholdId = state.sampleHouseholdId;
    state.viewingSample = true;
    const data = await apiRequest("/sample", {
      method: "POST",
      body: JSON.stringify({
        householdId: state.sampleHouseholdId,
        language: state.language,
      }),
    });
    state.timelineEntries = data.bills || [];
    showView("view-explain");
    renderExplanationView(state.timelineEntries.length - 1);
  } catch (err) {
    showAlert(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origText;
  }
}

async function handleConfirmSubmit() {
  if (!state.pendingDraft) {
    return;
  }
  showAlert("");
  const btn = document.getElementById("btn-confirm-submit");
  const origText = btn.textContent;
  btn.disabled = true;
  btn.textContent = t("loading");
  try {
    state.viewingSample = false;
    state.activeHouseholdId = state.householdId;
    const saved = await apiRequest("/bills", {
      method: "POST",
      body: JSON.stringify({
        householdId: state.householdId,
        language: state.language,
        ...state.pendingDraft,
      }),
    });
    await fetchHouseholdBillsAndShow(saved && saved.bill ? saved.bill.billId : null);
    state.pendingDraft = null;
    state.flaggedFields = [];
    state.warningFields = [];
  } catch (err) {
    showAlert(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = origText;
  }
}

function setUploadStatus(message) {
  const el = document.getElementById("upload-status");
  if (!message) {
    el.textContent = "";
    el.classList.add("hidden");
    return;
  }
  el.textContent = message;
  el.classList.remove("hidden");
}

function clearFlaggedHighlights() {
  document.getElementById("extract-flagged-banner").classList.add("hidden");
  state.flaggedFields = [];
  state.warningFields = [];
  [
    "period-start",
    "period-end",
    "bill-date",
    "due-date",
    "units-consumed",
    "total-amount",
  ].forEach((id) => {
    document.getElementById(id).classList.remove("field-flagged");
  });
}

function populateManualFormFromExtraction(fields, flaggedFields, ignoredLabels = []) {
  clearFlaggedHighlights();
  document.getElementById("period-start").value = fields.periodStart || "";
  document.getElementById("period-end").value = fields.periodEnd || "";
  document.getElementById("bill-date").value = fields.billDate || "";
  document.getElementById("due-date").value = fields.dueDate || "";
  document.getElementById("units-consumed").value =
    fields.unitsConsumed !== null && fields.unitsConsumed !== undefined ? String(fields.unitsConsumed) : "";
  document.getElementById("total-amount").value =
    fields.totalAmountDue !== null && fields.totalAmountDue !== undefined ? String(fields.totalAmountDue) : "";

  const container = document.getElementById("line-items-container");
  container.innerHTML = "";
  const items = Array.isArray(fields.lineItems) ? fields.lineItems : [];
  if (items.length > 0) {
    items.forEach((li) => addLineItemRow(li.label || "", li.amount ?? ""));
  } else {
    addLineItemRow("Energy Charges", "");
    addLineItemRow("Fixed Charges", "");
  }
  updateRunningSum();

  state.flaggedFields = Array.isArray(flaggedFields) ? [...flaggedFields] : [];
  state.ignoredLabels = Array.isArray(ignoredLabels) ? [...ignoredLabels] : [];
  syncManualDateWarnings();
}

function loadImageElement(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      resolve(img);
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error(t("photoInvalidType")));
    };
    img.src = url;
  });
}

function canvasToJpegBlob(canvas, quality) {
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          reject(new Error(t("photoFallback")));
          return;
        }
        resolve(blob);
      },
      "image/jpeg",
      quality
    );
  });
}

async function resizeImageToJpeg(file) {
  const allowed = ["image/jpeg", "image/png"];
  if (!file || !allowed.includes(file.type)) {
    throw new Error(t("photoInvalidType"));
  }
  const img = await loadImageElement(file);
  const maxDim = 1600;
  let width = img.naturalWidth || img.width;
  let height = img.naturalHeight || img.height;
  if (width > maxDim || height > maxDim) {
    if (width >= height) {
      height = Math.round((height * maxDim) / width);
      width = maxDim;
    } else {
      width = Math.round((width * maxDim) / height);
      height = maxDim;
    }
  }
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(img, 0, 0, width, height);

  const maxBytes = 5 * 1024 * 1024;
  let blob = await canvasToJpegBlob(canvas, 0.85);
  if (blob.size > maxBytes) {
    blob = await canvasToJpegBlob(canvas, 0.7);
  }
  if (blob.size > maxBytes) {
    throw new Error(t("photoTooLarge"));
  }
  return blob;
}

async function uploadPageToS3(file) {
  const jpegBlob = await resizeImageToJpeg(file);
  const presign = await apiRequest("/upload-url", {
    method: "POST",
    body: JSON.stringify({
      householdId: state.householdId,
      contentType: "image/jpeg",
      contentLength: jpegBlob.size,
    }),
  });

  const putResp = await fetch(presign.uploadUrl, {
    method: "PUT",
    headers: { "Content-Type": "image/jpeg" },
    body: jpegBlob,
  });
  if (!putResp.ok) {
    throw new Error(`Upload failed (${putResp.status})`);
  }
  return presign.s3Key;
}

function applyExtractionResponse(extracted) {
  const fields = extracted.fields || {};
  const flagged = extracted.flaggedFields || [];
  const ignored = extracted.ignored || [];
  populateManualFormFromExtraction(fields, flagged, ignored);

  const hasAllRequired =
    fields.periodStart &&
    fields.periodEnd &&
    fields.unitsConsumed !== null &&
    fields.unitsConsumed !== undefined &&
    fields.totalAmountDue !== null &&
    fields.totalAmountDue !== undefined;

  if (hasAllRequired) {
    state.pendingDraft = {
      periodStart: fields.periodStart,
      periodEnd: fields.periodEnd,
      billDate: fields.billDate || fields.periodEnd,
      dueDate: fields.dueDate || null,
      unitsConsumed: Number(fields.unitsConsumed),
      totalAmountDue: Number(fields.totalAmountDue),
      lineItems: Array.isArray(fields.lineItems) ? fields.lineItems : [],
    };
    renderReviewScreen(state.pendingDraft);
    showView("view-review");
  } else {
    showView("view-manual");
  }
}

async function handlePhotoSelected(file) {
  showAlert("");
  const uploadBtn = document.getElementById("btn-upload-photo");
  uploadBtn.disabled = true;
  try {
    setUploadStatus(t("photoPreparing"));
    setUploadStatus(t("photoUploading"));
    const s3Key = await uploadPageToS3(file);

    setUploadStatus(t("photoExtracting"));
    const extracted = await apiRequest("/extract", {
      method: "POST",
      body: JSON.stringify({
        householdId: state.householdId,
        s3Key,
      }),
    });
    applyExtractionResponse(extracted);
  } catch (err) {
    clearFlaggedHighlights();
    state.flaggedFields = [];
    showView("view-manual");
    showAlert(`${t("photoFallback")} (${err.message})`);
  } finally {
    setUploadStatus("");
    uploadBtn.disabled = false;
    document.getElementById("bill-photo-input").value = "";
  }
}

async function handleMultiPageExtract() {
  showAlert("");
  const pageIds = ["bill-photo-page-1", "bill-photo-page-2", "bill-photo-page-3"];
  const files = pageIds
    .map((id) => {
      const inp = document.getElementById(id);
      return inp && inp.files && inp.files[0] ? inp.files[0] : null;
    })
    .filter(Boolean);

  if (files.length === 0) {
    showAlert(t("noPagesSelected"));
    return;
  }

  const extractBtn = document.getElementById("btn-extract-pages");
  const uploadBtn = document.getElementById("btn-upload-photo");
  if (extractBtn) extractBtn.disabled = true;
  if (uploadBtn) uploadBtn.disabled = true;
  try {
    setUploadStatus(t("photoUploading"));
    const s3Keys = [];
    for (const file of files.slice(0, 3)) {
      s3Keys.push(await uploadPageToS3(file));
    }

    setUploadStatus(t("photoExtracting"));
    const extracted = await apiRequest("/extract", {
      method: "POST",
      body: JSON.stringify({
        householdId: state.householdId,
        s3Keys,
      }),
    });
    applyExtractionResponse(extracted);
  } catch (err) {
    clearFlaggedHighlights();
    state.flaggedFields = [];
    showView("view-manual");
    showAlert(`${t("photoFallback")} (${err.message})`);
  } finally {
    setUploadStatus("");
    if (extractBtn) extractBtn.disabled = false;
    if (uploadBtn) uploadBtn.disabled = false;
    pageIds.forEach((id) => {
      const inp = document.getElementById(id);
      if (inp) inp.value = "";
    });
  }
}

function handleDeleteMyData() {
  const confirmBox = document.getElementById("delete-confirm-box");
  if (confirmBox) {
    confirmBox.classList.toggle("hidden");
  }
}

async function executeDeleteMyData() {
  showAlert("");
  const btn = document.getElementById("btn-confirm-delete");
  const deleteTrigger = document.getElementById("btn-delete-data");
  const origText = btn.textContent;
  btn.disabled = true;
  if (deleteTrigger) deleteTrigger.disabled = true;
  btn.textContent = t("loading");
  try {
    const hid = state.activeHouseholdId || state.householdId || getOrCreateHouseholdId();
    await apiRequest(`/household/${encodeURIComponent(hid)}`, {
      method: "DELETE",
    });
    state.timelineEntries = [];
    state.pendingDraft = null;
    state.selectedIndex = -1;
    resetManualForm();
    clearExplainViewDom();
    const confirmBox = document.getElementById("delete-confirm-box");
    if (confirmBox) confirmBox.classList.add("hidden");
    if (!state.viewingSample || hid === state.householdId) {
      state.householdId = generateUuid();
      localStorage.setItem(STORAGE_KEYS.householdId, state.householdId);
    }
    state.sampleHouseholdId = "";
    state.viewingSample = false;
    state.activeHouseholdId = state.householdId;
    showView("view-home");
    setUploadStatus(t("deletedSuccess"));
  } catch (err) {
    showAlert(err.message);
    window.scrollTo({ top: 0, behavior: "smooth" });
  } finally {
    btn.disabled = false;
    if (deleteTrigger) deleteTrigger.disabled = false;
    btn.textContent = origText;
  }
}

function init() {
  state.householdId = getOrCreateHouseholdId();
  state.activeHouseholdId = state.householdId;
  const savedLang = localStorage.getItem(STORAGE_KEYS.language);
  if (savedLang && UI_TEXT[savedLang]) {
    state.language = savedLang;
  }

  const savedApi = localStorage.getItem(STORAGE_KEYS.apiBaseUrl);
  if (savedApi) {
    document.getElementById("api-base-url").value = savedApi;
  }

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const nextLang = btn.dataset.lang;
      if (!nextLang || nextLang === state.language) return;
      state.language = nextLang;
      localStorage.setItem(STORAGE_KEYS.language, nextLang);
      applyTranslations();
      if (
        document.getElementById("view-explain").classList.contains("active") &&
        getApiBaseUrl()
      ) {
        try {
          await fetchHouseholdBillsAndShow();
        } catch (err) {
          showAlert(err.message);
        }
      }
    });
  });

  document.getElementById("btn-save-api-url").addEventListener("click", () => {
    const val = document.getElementById("api-base-url").value.trim().replace(/\/+$/, "");
    localStorage.setItem(STORAGE_KEYS.apiBaseUrl, val);
    showAlert("");
    const btn = document.getElementById("btn-save-api-url");
    btn.textContent = t("apiSaved");
    setTimeout(() => {
      btn.textContent = t("btnSaveApiUrl");
    }, 1500);
  });

  document.getElementById("btn-try-sample").addEventListener("click", handleTrySample);

  const photoInput = document.getElementById("bill-photo-input");
  document.getElementById("btn-upload-photo").addEventListener("click", () => {
    photoInput.click();
  });
  photoInput.addEventListener("change", () => {
    if (photoInput.files && photoInput.files[0]) {
      handlePhotoSelected(photoInput.files[0]);
    }
  });
  document.getElementById("btn-extract-pages").addEventListener("click", handleMultiPageExtract);

  document.getElementById("btn-enter-manual").addEventListener("click", () => {
    clearFlaggedHighlights();
    state.flaggedFields = [];
    showView("view-manual");
  });

  document.getElementById("btn-add-another").addEventListener("click", () => {
    showView("view-manual");
  });

  document.getElementById("btn-delete-data").addEventListener("click", handleDeleteMyData);
  document.getElementById("btn-confirm-delete").addEventListener("click", executeDeleteMyData);
  document.getElementById("btn-cancel-delete").addEventListener("click", () => {
    const confirmBox = document.getElementById("delete-confirm-box");
    if (confirmBox) confirmBox.classList.add("hidden");
  });

  [
    ["period-start", "periodStart"],
    ["period-end", "periodEnd"],
    ["bill-date", "billDate"],
    ["due-date", "dueDate"],
    ["units-consumed", "unitsConsumed"],
    ["total-amount", "totalAmountDue"],
  ].forEach(([id, fieldName]) => {
    const el = document.getElementById(id);
    if (el) {
      const onFieldChange = () => {
        if (el.value.trim() !== "") {
          clearFlaggedFieldOnManualInput(fieldName);
        }
        syncManualDateWarnings();
      };
      el.addEventListener("change", onFieldChange);
      el.addEventListener("input", onFieldChange);
    }
  });

  document.querySelectorAll(".btn-back").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.dataset.target) {
        showView(btn.dataset.target);
      }
    });
  });

  document.getElementById("btn-edit-again").addEventListener("click", () => {
    showView("view-manual");
  });

  document.getElementById("btn-add-line-item").addEventListener("click", () => {
    addLineItemRow();
  });

  document.getElementById("manual-bill-form").addEventListener("submit", (e) => {
    e.preventDefault();
    showAlert("");

    const periodStart = document.getElementById("period-start").value.trim();
    const periodEnd = document.getElementById("period-end").value.trim();
    const billDate = document.getElementById("bill-date").value.trim();
    const dueDate = document.getElementById("due-date").value.trim();
    const unitsRaw = document.getElementById("units-consumed").value.trim();
    const totalRaw = document.getElementById("total-amount").value.trim();

    const units = Number(unitsRaw);
    const total = Number(totalRaw);

    if (
      !periodStart ||
      !periodEnd ||
      unitsRaw === "" ||
      totalRaw === "" ||
      Number.isNaN(units) ||
      units < 0 ||
      Number.isNaN(total) ||
      total < 0
    ) {
      showAlert(t("validationMissing"));
      return;
    }

    const psMs = parseStrictIsoDate(periodStart);
    const peMs = parseStrictIsoDate(periodEnd);
    const bdOk = !billDate || parseStrictIsoDate(billDate) !== null;
    const ddOk = !dueDate || parseStrictIsoDate(dueDate) !== null;
    if (psMs === null || peMs === null || !bdOk || !ddOk) {
      showAlert(t("validationInvalidDate"));
      return;
    }

    syncManualDateWarnings();

    const { error, items } = collectLineItems();
    if (error) {
      showAlert(error);
      return;
    }

    const filledNow = new Set([
      periodStart ? "periodStart" : "",
      periodEnd ? "periodEnd" : "",
      billDate ? "billDate" : "",
      dueDate ? "dueDate" : "",
      unitsRaw !== "" ? "unitsConsumed" : "",
      totalRaw !== "" ? "totalAmountDue" : "",
      items.length > 0 ? "lineItems" : "",
    ]);
    if (state.flaggedFields.length > 0) {
      state.flaggedFields = state.flaggedFields.filter((f) => !filledNow.has(f));
      renderExtractFlaggedBannerAndHighlights();
    }

    state.pendingDraft = {
      periodStart,
      periodEnd,
      billDate: billDate || periodEnd,
      dueDate: dueDate || null,
      unitsConsumed: Math.round(units * 100) / 100,
      totalAmountDue: Math.round(total * 100) / 100,
      lineItems: items,
    };

    renderReviewScreen(state.pendingDraft);
    showView("view-review");
  });

  document.getElementById("btn-confirm-submit").addEventListener("click", handleConfirmSubmit);

  // Seed two blank common rows for convenience on manual form
  addLineItemRow("Energy Charges", "");
  addLineItemRow("Fixed Charges", "");
  applyTranslations();
}

document.addEventListener("DOMContentLoaded", init);
