# Deskline | IT service desk on AWS
## Live Project & Demonstration

🌐 [Live Application](https://mu68najlpe.execute-api.us-east-2.amazonaws.com/)

🎥 [Watch Project Demonstration](https://drive.google.com/file/d/1HvDCBAOAvHSS-L665IedPDkZfK7OLajt/view?usp=sharing)

Emmanuel Kwabena Agyei · Codomax Digital Solutions · Module 07

Deskline helps a user report an IT issue, identify the likely support team and retrieve the result later. A browser sends preset choices to a Python function. The function assigns a priority, saves the ticket and returns a suggested first step. This public training demo simulates routing. It sends no notifications and has no staff queue or status editor.

![Deskline architecture](architecture.png)

## Deploy from a Chromebook

1. Extract the ZIP in Files. Keep Deskline.json intact. It contains the website, Lambda code and infrastructure configuration.
2. In the AWS console choose US East (Ohio). Open CloudFormation, then Stacks. Choose Create stack and the option for new resources (standard). Use an identity authorized to create the listed resources and pass the Lambda execution role.
3. Choose an existing template, then Upload a template file. Select Deskline.json. Choose Next and name the stack deskline-module07.
4. Leave stack options at their defaults. Review the resources and acknowledge IAM resource creation if prompted. Submit once. Charges can apply for usage. The public endpoint accepts anonymous requests.
5. Wait for CREATE_COMPLETE. Open the stack's Outputs tab. Copy WebsiteURL and open it in a new tab. The default stage serves the homepage at the root. Use this HTTPS URL for the Live Website field.
6. For the GitHub repository, create aws-deskline and upload the extracted files together at the repository root. Add the WebsiteURL to the repository About section. Keep the demo script and LinkedIn draft private if preferred.

## How a request works

- GET / returns index.html with inline CSS and JavaScript. The form and API share an origin.
- POST /tickets accepts exactly two string fields. Example input is `{"issue":"wifi","scope":"Entire office"}`. The function accepts wifi, printer, email or software. Scope must be One person, One team or Entire office.
- Incidents receive P3, P2 or P1 as the impact grows. Software installations are planned P4 service requests for any scope. The assignment rule is specific to this exercise.
- DynamoDB stores the issue, impact, classification, team, priority, suggested action, Open status and expiry under a random 32-character ticket code. The function returns HTTP 201 on creation.
- POST /lookup accepts a JSON object with a single code field. It uses a consistent read and returns HTTP 200, 400 for a malformed code or 404 for an unknown or expired ticket.

## Access and retention

The API allows public creation and lookup. Anyone possessing a code can retrieve that ticket. Use fictional examples only and keep codes out of screenshots. The form has no personal information fields. The API rejects additional fields. There is no listing route. API Gateway throttling targets two requests per second with a burst of six. Throttling does not cap costs.

The Lambda role permits GetItem and PutItem on this one table and log writes to its log group. Invocation permission is scoped to this API. Responses disable caching. Lookup stops at 24 hours even though DynamoDB TTL cleanup can take several days. CloudWatch Logs retains runtime logs for seven days. A production deployment would need authenticated users and per-ticket authorization.

## Verify the live deployment

| Action | Expected result |
| --- | --- |
| Create Office Wi-Fi outage for Entire office | P1 · Critical, Incident, Network support |
| Copy code, reload page, choose Find ticket and paste code | Same ticket and priority |
| Create Software installation for One person | P4 · Planned, Service request, Desktop support |
| Search for 32 zeros | Ticket not found or expired |

Capture the homepage and test results. Hide codes, account identifiers and console URLs before sharing. Record the demo using DEMO.md. Save the video link with your project documentation and submit the repository, website and LinkedIn post links on the dashboard.

## Maintenance and troubleshooting

- Local checks use Python 3. Run `python3 test_local.py` from this directory for in-memory tests of the packaged handler. AWS credentials are unnecessary.
- After editing index.py or index.html, run `python3 package.py` to regenerate Deskline.json. In CloudFormation update the existing stack with the replacement template. A GitHub commit alone does not redeploy this project.
- If creation fails, check Events for the earliest CREATE_FAILED resource and its status reason. For HTTP 500 errors, inspect the CloudWatch log group named in Outputs. For throttling, pause and retry.
- Keep the stack available during grading. After review, deleting the stack removes its table, tickets, API, function, role and logs. Check for the uploaded template in the console-managed S3 bucket separately. Leave unrelated projects intact.
