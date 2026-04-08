/**
 * ╔═══════════════════════════════════════════════════════════════════════════╗
 * ║          PROPERTY LOOKUP - QUICK REFERENCE CARD                          ║
 * ╚═══════════════════════════════════════════════════════════════════════════╝
 */

/* ═══════════════════════════════════════════════════════════════════════════
   🚀 QUICK START (Copy-Paste)
   ═════════════════════════════════════════════════════════════════════════ */

# 1. Create .env file
echo REACT_APP_API_URL=http://localhost:8000/api/v1 > frontend/propintel-main/.env

# 2. Install dependencies
cd frontend/propintel-main
npm install

# 3. Start development server
npm run dev

# 4. Navigate to:
http://localhost:5173/dashboard

/* ═══════════════════════════════════════════════════════════════════════════
   📁 FILE LOCATIONS
   ═════════════════════════════════════════════════════════════════════════ */

Main Component:
  frontend/propintel-main/src/components/PropertyLookup.jsx

API Service:
  frontend/propintel-main/src/services/api.js

Styles:
  frontend/propintel-main/src/styles/property.css

Dashboard (Integration):
  frontend/propintel-main/src/pages/Dashboard.jsx

Documentation:
  frontend/propintel-main/PROPERTY_LOOKUP_GUIDE.md
  TROUBLESHOOTING.md (root directory)
  IMPLEMENTATION_SUMMARY.md (root directory)

/* ═══════════════════════════════════════════════════════════════════════════
   🔑 KEY FUNCTIONS
   ═════════════════════════════════════════════════════════════════════════ */

// API SERVICE (src/services/api.js)

api.call(module, action, params)
  → Generic dispatcher caller
  → Auto-attaches JWT token
  → Returns Promise<response>
  
api.startSession(params)
  → Phase 1: Get CAPTCHA
  → Params: {district, taluka, village, survey_number}
  → Returns: {session_id, captcha_image_b64}
  
api.submitCaptcha(sessionId, captchaAnswer)
  → Phase 2: Submit CAPTCHA
  → Returns: {status, images[], pdf, raw_extract}
  
api.downloadPDF(pdfBase64, filename)
  → Trigger browser download
  → Converts base64 → Blob → download
  
api.getDistricts(), getTalukas(districtId), getVillages(disId, talId)
  → Fetch dropdown data

// COMPONENT (src/components/PropertyLookup.jsx)

useEffect(...) - Initialize districts
useEffect(...) - Auto-focus CAPTCHA, auto-scroll

handleDistrictChange(id) - Cascade load talukas
handleTalukaChange(id) - Cascade load villages
handleVillageChange(id) - Update form state

handleSearch() - Phase 1 API call
handleSubmitCaptcha() - Phase 2 API call
handleRefreshCaptcha() - Retry Phase 1
handleReset() - Clear all state

handleDownloadPDF() - Download PDF
handleDownloadImage(index) - Download image
handleDownloadImages() - Batch download images (future)

/* ═══════════════════════════════════════════════════════════════════════════
   🎨 CSS CLASSES (property.css)
   ═════════════════════════════════════════════════════════════════════════ */

Layout Classes:
  .property-form - Main container
  .form-group - Form input group
  .form-row - Horizontal layout
  .form-textarea - Text area styling

Button Classes:
  .btn - Base button
  .btn-primary - Primary action (blue)
  .btn-secondary - Secondary action (gray)
  .btn-link - Link-style button
  .btn:disabled - Disabled state

Alert Classes:
  .alert - Base alert
  .alert-error - Error message (red)
  .alert-success - Success message (green)
  .alert-info - Info message (blue)

CAPTCHA Section:
  .captcha-section - Container
  .captcha-image - Image display
  .captcha-input - Text input

Results Section:
  .results-section - Container
  .images-grid - Image grid layout
  .image-item - Individual image
  .pdf-section - PDF download area

Responsive Breakpoints:
  @media (max-width: 1024px) - Tablet
  @media (max-width: 768px) - Mobile vertical
  @media (max-width: 480px) - Small mobile

/* ═══════════════════════════════════════════════════════════════════════════
   🔌 API ENDPOINTS
   ═════════════════════════════════════════════════════════════════════════ */

Phase 1 Request:
  POST /api/v1/process/
  {
    "module": "scraper",
    "action": "start_712_session",
    "params": {
      "district": "1",
      "taluka": "1",
      "village": "270100010001130000",
      "survey_number": "254"
    }
  }

Phase 1 Response:
  {
    "status": "success",
    "data": {
      "session_id": "abc123...",
      "captcha_image_b64": "iVBORw0KGgo...",
      "captcha_image_type": "image/png"
    }
  }

Phase 2 Request:
  POST /api/v1/process/
  {
    "module": "scraper",
    "action": "submit_712_captcha",
    "params": {
      "session_id": "abc123...",
      "captcha_answer": "EXAMPLE123"
    }
  }

Phase 2 Response:
  {
    "status": "success",
    "data": {
      "status": "success",
      "images": ["iVBORw0K...", "iVBORw0K..."],
      "pdf": "JVBERi0x...",
      "raw_extract": { /* data */ }
    }
  }

Helper Endpoints:
  GET /api/v1/process/?module=scraper&action=get_districts
  GET /api/v1/process/?module=scraper&action=get_talukas&district_id=1
  GET /api/v1/process/?module=scraper&action=get_villages&district_id=1&taluka_id=1

/* ═══════════════════════════════════════════════════════════════════════════
   🧠 STATE SHAPE
   ═════════════════════════════════════════════════════════════════════════ */

Full State Object:

{
  form: {
    district: "1",
    taluka: "1",
    village: "270100010001130000",
    survey_number: "254"
  },
  
  districts: [
    { id: "1", name: "Ahmednagar" },
    { id: "2", name: "Akola" },
    ...
  ],
  
  talukas: [
    { id: "1", name: "Taluka1" },
    ...
  ],
  
  villages: [
    { id: "270100010001130000", name: "Village1" },
    ...
  ],
  
  sessionId: "abc123def456",
  captchaImage: "iVBORw0KGgoAAAA...", // base64
  captchaAnswer: "EXAMPLE123", // user input
  
  results: {
    status: "success",
    images: [...],
    pdf: "...",
    raw_extract: {...}
  },
  
  extractedImages: ["iVBORw0K...", "iVBORw0K..."],
  pdfData: "JVBERi0x...",
  
  loading: false,
  error: null,
  message: "",
  phase: 0 // 0=form, 1=captcha, 2=results
}

/* ═══════════════════════════════════════════════════════════════════════════
   ⚡ COMMON PATTERNS
   ═════════════════════════════════════════════════════════════════════════ */

Error Handling Pattern:
  try {
    const response = await api.call(...);
    setResults(response);
    setMessage("Success!");
    setTimeout(() => setMessage(""), 5000);
  } catch (err) {
    setError(err.message);
    console.error("Error:", err);
  } finally {
    setLoading(false);
  }

Loading State Pattern:
  setLoading(true);
  try {
    // API call
  } finally {
    setLoading(false);
  }

Cascading Dropdown Pattern:
  const handleDistrictChange = (districtId) => {
    setForm(prev => ({ ...prev, district: districtId }));
    // Fetch talukas for this district
    api.getTalukas(districtId)
      .then(data => setTalukas(data))
      .catch(...);
  }

Auto-focus Pattern:
  const inputRef = useRef(null);
  useEffect(() => {
    if (phase === 1 && inputRef.current) {
      inputRef.current.focus();
    }
  }, [phase]);
  
  <input ref={inputRef} ... />

Download Pattern:
  const downloadFile = (base64Data, filename) => {
    const binaryString = atob(base64Data);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    const blob = new Blob([bytes], { type: "application/pdf" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

/* ═══════════════════════════════════════════════════════════════════════════
   🐛 DEBUG TIPS
   ═════════════════════════════════════════════════════════════════════════ */

Browser Console Debugging:
  // Check state
  >> window.__DEBUG_STATE__ // (if exposed)
  
  // Check API URL
  >> window.REACT_APP_API_URL
  
  // Check auth token
  >> localStorage.getItem("authToken")
  
  // Check network requests
  >> Open DevTools → Network tab → Filter POST requests

Common Error Debugging:
  "REACT_APP_API_URL is not defined"
    Solution: Check .env file, restart dev server
    
  "API returns 404"
    Solution: Verify backend is running (http://localhost:8000)
    
  "Dropdowns empty"
    Solution: Check get_districts endpoint returns data (Network tab)
    
  "CAPTCHA not showing"
    Solution: Check start_712_session response has captcha_image_b64
    
  "Images not displaying"
    Solution: Check browser supports data: URLs, try hard refresh

DevTools Tips:
  1. F12 → Console: Type errors/logs
  2. F12 → Network: See all API calls
  3. F12 → Application: Check localStorage
  4. F12 → Elements: Inspect DOM structure
  5. F12 → Responsive: Test mobile layout

/* ═══════════════════════════════════════════════════════════════════════════
   ✅ TESTING CHECKLIST
   ═════════════════════════════════════════════════════════════════════════ */

□ Component renders on /dashboard
□ Districts populate on page load
□ Select district → talukas populate
□ Select taluka → villages populate
□ Can enter survey number
□ Search button disabled while loading
□ CAPTCHA image appears after search
□ CAPTCHA input focused automatically
□ Can enter CAPTCHA answer
□ Submit button disabled while loading
□ Results display after successful CAPTCHA
□ Images appear in grid
□ Can download PDF
□ Can download individual images
□ Error messages display in red
□ Error messages auto-clear after 5 seconds
□ Can search again after results
□ Loading spinner shows during requests
□ Works on mobile (responsive)
□ Keyboard navigation works (Tab, Enter)
□ No console errors (F12)

/* ═══════════════════════════════════════════════════════════════════════════
   📚 DOCUMENTATION QUICK LINKS
   ═════════════════════════════════════════════════════════════════════════ */

Implementation Guide:        frontend/propintel-main/PROPERTY_LOOKUP_GUIDE.md
Troubleshooting Guide:       TROUBLESHOOTING.md
Complete Summary:            IMPLEMENTATION_SUMMARY.md
Quick Reference:             This file

API Documentation:           See PROPERTY_LOOKUP_GUIDE.md > API INTEGRATION
Component Structure:         See IMPLEMENTATION_SUMMARY.md > ARCHITECTURE
State Management:            See IMPLEMENTATION_SUMMARY.md > STATE MANAGEMENT
CSS Customization:           See PROPERTY_LOOKUP_GUIDE.md > CUSTOMIZATION

/* ═══════════════════════════════════════════════════════════════════════════
   🎯 NEXT STEPS
   ═════════════════════════════════════════════════════════════════════════ */

1. Verify environment: npm run dev
2. Check .env is set correctly
3. Test dropdown population
4. Test full 3-phase flow
5. Review console for errors
6. Test on mobile
7. Then: Deploy to production

/* ═══════════════════════════════════════════════════════════════════════════
   ✅ STATUS: READY TO USE
   ═════════════════════════════════════════════════════════════════════════ */

All files created and integrated.
All documentation complete.
Ready for testing and deployment.

