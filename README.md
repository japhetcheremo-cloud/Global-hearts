# GLOBAL HEARTS — Complete Dating Platform

**Where genuine singles meet.**  
A complete, responsive Django dating platform connecting genuine singles in Kenya, across Africa, and worldwide.

## Features
- **Public Website**: Homepage, Membership & Country Pricing calculator, Safety Guidelines, Terms & Conditions, Customer Care & Support, Registration (18+ enforced), Login, Password Recovery.
- **Member Dashboard**: Overview, Discover Singles (country/age/gender/keyword search), Member Profiles, My Profile & Photo Gallery Manager, Real Private Messaging (with membership gate, unread counts, timestamps), Membership & Manual Payment Submission (M-Pesa Buy Goods Till & International), Payment History, Notifications, Blocked Members, Safety Reporting, Account & Privacy Settings, Support Tickets.
- **Administrator Dashboard (`/admin-dashboard/`)**: Role-based access (`Super Admin`, `Moderator`, `Finance Admin`, `Support Admin`), Member Verification/Suspension, Manual Payment Verification (prevents duplicate references, auto-activates 30-day membership), Membership Plan & Subscription Management, Dynamic Country Pricing & M-Pesa Till Settings, Reports Moderation, Support Ticket Replies, Website Content Management (CMS), Dynamic WhatsApp (`https://wa.me/...`) & Telegram (`https://t.me/...`) Settings, and Activity Audit Logs.
- **Django Admin**: Available at `/django-admin/`.

## Local Setup
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_global_hearts
python manage.py runserver
```

### Default Seeded Accounts (Local Demo)
- **Administrator**: `admin@globalhearts.app` / `AdminPass123!`
- **Sample Member**: `brian@example.com` / `MemberPass123!` (Active 30-day membership)
- **Sample Free Member**: `halima@example.com` / `MemberPass123!`

> Remember to update the official WhatsApp number, Telegram username, and M-Pesa Buy Goods Till number inside the **Administrator Dashboard** (`/admin-dashboard/customer-care/` and `/admin-dashboard/pricing/`), and change default passwords before deploying publicly.

## GitHub & Vercel Deployment
1. Push this repository to GitHub.
2. Connect the repository to Vercel (`vercel.json` and `api/index.py` are pre-configured).
3. Set environment variables in Vercel:
   - `SECRET_KEY`
   - `DEBUG=False`
   - `DATABASE_URL` (PostgreSQL connection string, e.g. Neon / Supabase / Railway)
   - `ALLOWED_HOSTS=.vercel.app,yourdomain.com`
   - `CSRF_TRUSTED_ORIGINS=https://your-project.vercel.app`
4. Run migrations & initial seed against your PostgreSQL database (`python manage.py migrate && python manage.py seed_global_hearts`).
