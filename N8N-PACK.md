# n8n Lead Automation Pack (MVP)

A small, practical pack of n8n workflow templates for lead capture, notification, and review-first follow-up.

## Includes
- `templates/lead-capture-to-slack.json` - Webhook lead -> normalize -> Slack notification
- `templates/lead-capture-to-email.json` - Webhook lead -> normalize -> email notification
- `templates/quote-followup-reminder.json` - Schedule trigger -> pending quotes placeholder -> reminder
- `templates/lead-capture-to-google-sheets.json` - Webhook lead -> normalize -> Google Sheets append
- `templates/inbound-lead-autoreply-draft.json` - Webhook lead -> normalize -> draft reply (no send)
- `templates/form-lead-to-crm-webhook.json` - Webhook lead -> normalize -> generic CRM HTTP request
- `templates/daily-lead-summary.json` - Daily schedule -> summary placeholder -> email summary

## Validation
```bash
python validate_templates.py
```

## Notes
- Templates only. No credentials included.
- Test in n8n before production use.
- Review all messages before sending to real leads.
- License: MIT (see LICENSE).
