# Screenshots Checklist (PNG only, no GIFs)

Use a ~1280x720 browser window. Save into this folder with these exact names.

| File | What to capture |
|---|---|
| 01-landing.png | `http://<ec2-ip>/` logged out: hero text + login/register card |
| 02-dashboard-links.png | Dashboard with 4-6 links, varied click counts, one custom slug, one expired badge |
| 03-create-link.png | Create form filled in (URL, custom slug, expiry) with the green "Created ..." message |
| 04-analytics-charts.png | A link with real traffic: line chart, referrer bars, doughnut, countries table. Generate data first from different browsers/phone/referrers |
| 05-qr-code.png | Downloaded QR PNG next to its short URL, or a phone scanning it |
| 06-swagger-api.png | `http://<ec2-ip>/api/docs` with endpoint groups expanded (optionally an authorized 200 response) |
| 07-jenkins-pipeline.png | Jenkins Stage View with all 6 stages green |

Before saving, blur or crop: EC2 public/private IPs, JWT tokens (Authorize dialog, dev tools), AWS account ID, personal emails.
