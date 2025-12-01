import json, urllib.request, datetime

BASE = "https://date.nager.at/api/v3/PublicHolidays/{year}/{country}"

def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AgentWorkshop/1.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))

def _resp(event, status, body):
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": event.get("actionGroup", "NagerPublicHolidays"),
            "apiPath": event.get("apiPath", "/api/v3/PublicHolidays/{year}/{countryCode}"),
            "httpMethod": event.get("httpMethod", "GET"),
            "httpStatusCode": status,
            "responseBody": {"application/json": {"body": json.dumps(body)}},
        },
        "sessionAttributes": event.get("sessionAttributes", {}),
        "promptSessionAttributes": event.get("promptSessionAttributes", {}),
    }

def lambda_handler(event, context):
    # Evento estándar de Agents → Action Group (OpenAPI + Lambda)
    params = {p["name"]: p.get("value") for p in event.get("parameters", [])}
    year = params.get("year")
    country = params.get("countryCode")
    date_str = params.get("date")  # opcional AAAA-MM-DD

    if not year or not country:
        return _resp(event, 400, {"error": "year y countryCode son requeridos"})

    url = BASE.format(year=year, country=country)
    try:
        holidays = _get(url)  # array [{ date, localName, name, ... }]
        result = {"year": year, "countryCode": country, "count": len(holidays)}

        if date_str:
            result["queryDate"] = date_str
            match = next((h for h in holidays if h.get("date") == date_str), None)
            result["isHoliday"] = bool(match)
            result["holidayName"] = match.get("localName") or match.get("name") if match else None

        return _resp(event, 200, result)
    except Exception as e:
        return _resp(event, 500, {"error": str(e)})