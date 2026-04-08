/**
 * PROPERTY LOOKUP - TROUBLESHOOTING GUIDE
 */

/* ============================================================================
   ❌ PROBLEM: "REACT_APP_API_URL is not defined" errors
   ============================================================================ */

SYMPTOM:
  API calls fail with 404 or hang indefinitely
  Console shows: "Calling undefined/process/"

SOLUTION:
  1. Create .env file in frontend root:
     echo REACT_APP_API_URL=http://localhost:8000/api/v1 > .env
     
  2. Restart Vite dev server (Ctrl+C, then npm run dev)
  
  3. Verify in browser console:
     - Open DevTools (F12)
     - Console tab
     - Type: window.REACT_APP_API_URL
     - Should display: http://localhost:8000/api/v1

/* ============================================================================
   ❌ PROBLEM: Dropdowns are empty (districts, talukas, villages)
   ============================================================================ */

SYMPTOM:
  "Select District" dropdown has no options
  Console shows no errors

SOLUTION:
  1. Verify backend helper endpoints return data:
     - GET /api/v1/process/?module=scraper&action=get_districts
     - Should return: { "status": "success", "data": [...] }
     
  2. Check backend has registered these actions in services.py:
     - Look for: register_action("scraper", "get_districts", ...)
     
  3. Test in backend:
     curl http://localhost:8000/api/v1/process/?module=scraper&action=get_districts
     
  4. If still empty, verify database has seed data:
     python manage.py shell
     >>> from modules.property.schema import District
     >>> District.objects.count()  # Should be > 0

/* ============================================================================
   ❌ PROBLEM: "Search failed: undefined" error
   ============================================================================ */

SYMPTOM:
  Click "Search for 7/12" → Red error box shows "Search failed: undefined"
  Cannot see actual error

SOLUTION:
  1. Open browser DevTools (F12)
  2. Network tab → Click "Search for 7/12"
  3. Find POST request to localhost:8000/api/v1/process/
  4. Click on it → Click "Response" tab
  5. Look for error message in response
  
  Common causes:
    - Invalid district/taluka/village combination
    - Survey number not set
    - Backend scraper not running chromedriver
    - Form missing required fields

/* ============================================================================
   ❌ PROBLEM: CAPTCHA image not displaying
   ============================================================================ */

SYMPTOM:
  Phase 1 succeeds, get to CAPTCHA screen
  "Enter CAPTCHA" shows gray box (no image)

SOLUTION:
  1. Check backend is sending base64 image:
     - Open DevTools Network tab
     - Find start_712_session response
     - Search for "iVBOR" (PNG header) in response
     - If not present, backend not capturing CAPTCHA image
     
  2. Verify backend has PIL or Pillow:
     pip install pillow
     
  3. Check chromedriver is running:
     ps aux | grep chromedriver
     
  4. Test backend manually:
     python -c "from modules.scraper.bhulekh_scraper import start_712_session; print(start_712_session({...}))"

/* ============================================================================
   ❌ PROBLEM: CAPTCHA submission hangs (loading spinner never stops)
   ============================================================================ */

SYMPTOM:
  Enter CAPTCHA text → Click Submit
  Spinner appears and never completes
  Page becomes unresponsive

SOLUTION:
  1. Check backend is running:
     curl http://localhost:8000/api/v1/process/
     Should get response (any response, even 400 OK)
     
  2. Check for backend errors:
     tail -f propintel_backend/logs/error.log
     Look for timeout, connection, or selenium errors
     
  3. Increase backend timeout if needed:
     - Edit bhulekh_scraper.py
     - Change wait times: if timeout > X seconds, increase
     
  4. Check session is still valid:
     - Phase 1 response has session_id
     - Phase 2 request must use same session_id
     - If > 5 minutes passed, session expired (restart)

/* ============================================================================
   ❌ PROBLEM: Results show but no images appear
   ============================================================================ */

SYMPTOM:
  CAPTCHA submitted successfully
  Results page shows message "2 images found"
  But image grid is empty

SOLUTION:
  1. Check response contains base64 images:
     - Network tab → submit_712_captcha response
     - Should have: "images": ["iVBOR...", "iVBOR..."]
     
  2. Check React is rendering images:
     - DevTools → Elements tab
     - Search for "img" tags
     - Should have <img src="data:image/png;base64,...">
     
  3. If images[] array exists but not rendering:
     - Check property.css loaded (.images-grid should exist)
     - Verify browser supports data: URLs (all modern browsers do)
     - Try hard refresh: Ctrl+Shift+R (clear cache)

/* ============================================================================
   ❌ PROBLEM: PDF download not working
   ============================================================================ */

SYMPTOM:
  Click "Download PDF" button
  Nothing happens (no download, no error)

SOLUTION:
  1. Check browser console for errors:
     - F12 → Console tab
     - Usually shows: "Cannot read property '...' of null"
     
  2. Verify PDF data in response:
     - Network tab → submit_712_captcha response
     - Search for "pdf": "JVBERi" (PDF header)
     - If not present, backend not generating PDF
     
  3. Check Pillow installed on backend:
     python -c "from PIL import Image; print('OK')"
     If error: pip install pillow
     
  4. Test PDF generation manually:
     python scripts/test_pdf_generation.py

/* ============================================================================
   ❌ PROBLEM: "CAPTCHA incorrect" message appears
   ============================================================================ */

SYMPTOM:
  Enter CAPTCHA text, click Submit
  Error: "CAPTCHA incorrect. Please try again."
  But your CAPTCHA seems correct

SOLUTION:
  1. Backend may have validated against wrong answer
     - CAPTCHA on screen matches browser session
     - Hidden answer should match what backend captured
     - If mismatch, backend needs restart
     
  2. Session may have changed:
     - CAPTCHA expires if not submitted within 2 minutes
     - Take screenshot of CAPTCHA, then submit answer immediately
     
  3. Backend CAPTCHA solver may be wrong:
     - This is a known limitation: backend requires manual CAPTCHA entry
     - No OCR auto-solver implemented (security by design)
     
  4. To debug:
     - Check backend logs for CAPTCHA answer backend expected
     - Compare with what you entered
     - If completely different, CAPTCHA not captured correctly

/* ============================================================================
   ❌ PROBLEM: "Session expired" error on Phase 2
   ============================================================================ */

SYMPTOM:
  CAPTCHA appears correctly
  Wait > 5 minutes
  Click Submit CAPTCHA
  Error: "Session expired"

SOLUTION:
  This is expected behavior (TTL = 300 seconds)
  
  To fix:
  1. Click "Search again" button
  2. Fill form and resubmit
  3. Complete CAPTCHA within 5 minutes
  
  To increase TTL:
  1. Edit backend: modules/scraper/bhulekh_scraper.py
  2. Find: SESSION_TTL = 300
  3. Change to: SESSION_TTL = 900  # 15 minutes
  4. Restart backend

/* ============================================================================
   ❌ PROBLEM: CORS error (Access-Control-Allow-Origin)
   ============================================================================ */

SYMPTOM:
  Console shows:
  "Access to XMLHttpRequest at 'http://localhost:8000/...'
   from origin 'http://localhost:5173' has been blocked by CORS policy"

SOLUTION:
  1. Add CORS to backend Django settings:
     Edit propintel_backend/propintel/settings.py
     
     Add to INSTALLED_APPS:
     'corsheaders',
     
     Add to MIDDLEWARE (before CommonMiddleware):
     'corsheaders.middleware.CorsMiddleware',
     
     Add at bottom:
     CORS_ALLOWED_ORIGINS = [
         "http://localhost:5173",
         "http://127.0.0.1:5173",
     ]
     
  2. Restart Django backend:
     python manage.py runserver

/* ============================================================================
   ❌ PROBLEM: JWT authentication failing
   ============================================================================ */

SYMPTOM:
  API calls return 401 Unauthorized
  Console shows: "Authorization failed"

SOLUTION:
  1. Verify user is logged in:
     - Must complete login flow first
     - localStorage should have 'authToken'
     - Check: DevTools → Application → Local Storage → authToken
     
  2. If token missing:
     - Navigate to login page
     - Enter credentials
     - Should redirect to dashboard after successful login
     - Check localStorage again
     
  3. If token present but 401 still fails:
     - Token may be expired
     - Log out and log in again
     - Or check backend validates tokens correctly
     
  4. Disable auth for testing (UNSECURE):
     - Edit api.js
     - Comment out getAuthToken() calls
     - This allows unauthenticated requests

/* ============================================================================
   ❌ PROBLEM: Form fields not validating
   ============================================================================ */

SYMPTOM:
  Can submit form with empty fields
  No error message shown

SOLUTION:
  This is expected - component validations are minimal.
  
  To add validation:
  1. Edit src/components/PropertyLookup.jsx
  2. Find handleSearch() function
  3. Add before API call:
     if (!form.district) {
       setError("District is required");
       return;
     }
     if (!form.survey_number) {
       setError("Survey number is required");
       return;
     }

/* ============================================================================
   ❌ PROBLEM: Styles not applying (PropertyLookup looks broken)
   ============================================================================ */

SYMPTOM:
  Component renders but looks unstyled
  Buttons are plain, no colors, no spacing

SOLUTION:
  1. Verify CSS file is created:
     Check: src/styles/property.css exists
     
  2. Check import in PropertyLookup.jsx:
     Should have: import '../styles/property.css';
     
  3. Verify Vite is serving CSS:
     - Network tab in DevTools
     - Should see property.css loaded
     - If 404, file is missing or path is wrong
     
  4. Hard refresh browser:
     Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)
     
  5. Check for CSS errors:
     - DevTools → Console
     - Look for errors loading CSS
     - Check property.css syntax (no typos)

/* ============================================================================
   ❌ PROBLEM: Mobile layout broken (buttons overlap, text tiny)
   ============================================================================ */

SYMPTOM:
  Works on desktop
  On mobile: text unreadable, buttons overlap, can't input

SOLUTION:
  1. Check viewport meta tag in index.html:
     Should have: <meta name="viewport" content="width=device-width, initial-scale=1.0">
     
  2. Check property.css media queries:
     @media (max-width: 768px) { ... }
     Should exist in file
     
  3. Test responsive:
     - DevTools (F12)
     - Click device toggle (top left)
     - Select iPhone/iPad
     - Refresh page
     - Should adapt layout
     
  4. If still broken:
     - Check CSS variables are defined
     - Check font-size isn't hardcoded to huge value
     - Check max-width isn't blocking responsive

/* ============================================================================
   ✅ VERIFICATION CHECKLIST
   ============================================================================ */

Run through these to verify everything works:

□ Backend running on http://localhost:8000
□ Frontend running on http://localhost:5173
□ Can navigate to /dashboard
□ PropertyLookup component renders
□ Districts dropdown has data
□ Can select district → talukas populate
□ Can select taluka → villages populate
□ Can enter survey number
□ Click Search → CAPTCHA image appears
□ Enter CAPTCHA answer → results display
□ Can download PDF
□ Can download images
□ Error messages display correctly
□ Mobile layout is responsive
□ No console errors (F12)

If all ✅, system is working correctly!

/* ============================================================================
*/
