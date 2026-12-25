"""Deskline public demo. CloudFormation appends the page at packaging time."""
import base64
import json
import os
import re
import secrets
import time
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
issues = {
    "wifi": ("Office Wi-Fi outage", "Incident", "Network support", "Check whether a wired connection still works."),
    "email": ("Email unavailable", "Incident", "Messaging support", "Try webmail to check whether the issue affects only your mail app."),
    "printer": ("Printer offline", "Incident", "Workplace IT", "Check the printer display for a paper jam or network warning."),
    "software": ("Software installation", "Service request", "Desktop support", "Check the approved software catalog for the application."),
}
priorities = {"One person": "P3 · Normal", "One team": "P2 · High", "Entire office": "P1 · Critical"}


def reply(code, data):
    html = isinstance(data, str)
    return {"statusCode": code, "headers": {
        "content-type": "text/html; charset=utf-8" if html else "application/json",
        "cache-control": "no-store", "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer",
        "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    }, "body": data if html else json.dumps(data)}


def handler(event, context):
    route = event.get("routeKey")
    if route == "GET /":
        return reply(200, PAGE)
    try:
        raw = event.get("body") or ""
        if len(raw) > 1024:
            return reply(413, {"error": "Request too large."})
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw, validate=True)
        data = json.loads(raw)
        if not isinstance(data, dict) or any(not isinstance(x, str) for x in data.values()):
            raise ValueError
    except (ValueError, RecursionError):
        return reply(400, {"error": "Check the submitted fields."})
    now = int(time.time())
    if route == "POST /tickets":
        if set(data) != {"issue", "scope"} or data["issue"] not in issues or data["scope"] not in priorities:
            return reply(400, {"error": "Select a listed issue and impact."})
        label, kind, team, tip = issues[data["issue"]]
        priority = priorities[data["scope"]] if kind == "Incident" else "P4 · Planned"
        ticket = dict(code=secrets.token_hex(16), issue=label, kind=kind, team=team,
                      scope=data["scope"], priority=priority, tip=tip, status="Open",
                      expires=now + 86400)
        table.put_item(Item=ticket, ConditionExpression="attribute_not_exists(#k)",
                       ExpressionAttributeNames={"#k": "code"})
        ticket.pop("expires")
        return reply(201, ticket)
    if route == "POST /lookup":
        if set(data) != {"code"} or not re.fullmatch("[a-f0-9]{32}", data["code"]):
            return reply(400, {"error": "Enter the full 32-character ticket code."})
        ticket = table.get_item(Key=data, ConsistentRead=True).get("Item")
        if not ticket or ticket.pop("expires") <= now:
            return reply(404, {"error": "Ticket not found or expired."})
        return reply(200, ticket)
    return reply(404, {"error": "Unknown route."})
