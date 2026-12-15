# PDEA's Baburaoji Gholap College, Sangvi, Pune — Final Production Web App & PWA (`v8`)

Complete, zero-cost (`₹0` Free Tier) deployable full-stack web application & installable mobile app (PWA) for **Baburaoji Gholap College (`pdeabgcollege.edu.in`)**.

## Integrated Production Features
1. **Real-Time Dual OTP Password Reset (`app/otp_service.py`):**
   - **Free SMTP Email OTP (Gmail App Password / Brevo 300/day free):** Sends real 6-digit OTPs instantly when `SMTP_USER` and `SMTP_APP_PASSWORD` are configured.
   - **Zero-Config Demo Mode:** Automatically displays a test OTP on screen if SMTP keys are left blank during local/college demos.
2. **Salted PBKDF2-SHA256 Password Encryption (`app/security.py`):**
   - Passwords are stored strictly as 120,000-iteration salted PBKDF2-SHA256 cryptographic hashes.
3. **Course-Specific Student Verification & Private Teacher Doubt Chat Rooms:**
   - Admitted students verify their Roll ID (`BGC-BCS-SY-2026-01`) + Mobile to unlock **only** their department's Google Meet classes, study notes, and private teacher Doubt Chat Room.
   - Admin admission approval (`Admitted` status) automatically generates a structured Class-Year Roll Number (`BGC-{DEPT}-{YEAR}-2026-{SEQ}`).
4. **Campus Events & Photo Gallery + Hero Slider:**
   - Office Admin can upload event photos from device (`POST /api/admin/events/upload`) or paste HTTPS/Cloudinary URLs.
5. **Hybrid TF-IDF RAG BG-AI Chatbot + Silent PII Guardrails:**
   - Fixed bottom-right sticky chat launcher, single initial greeting, multilingual English/Hindi/Marathi replies, and automatic Aadhaar/phone/email masking.
