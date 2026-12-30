import json

import requests

import config

WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Freezing fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with hail",
}

WEATHER_WORDS = ["weather", "temperature", "raining", "how hot", "how cold"]


def load_projects():
    with open(config.PROJECTS_FILE, encoding="utf-8") as file:
        return json.load(file)


def get_project(project_id):
    for project in load_projects():
        if project["project_id"] == project_id:
            return project
    return {"error": "project not found"}


def mentions_project(question):
    question = question.lower()
    if "hl-" in question:
        return True
    for project in load_projects():
        for keyword in project["keywords"]:
            if keyword in question:
                return True
    return False


def describe_get_project():
    project_list = ""
    for project in load_projects():
        project_list = project_list + f"{project['project_id']} = {project['client']}, {project['name']}. "

    return {
        "type": "function",
        "function": {
            "name": "get_project",
            "description": "Get the record of one project: client, status, duration, team size, budget and tech stack. Projects: " + project_list,
            "parameters": {
                "type": "object",
                "properties": {
                    "project_id": {
                        "type": "string",
                        "description": "The project id, for example HL-2024-017",
                    },
                },
                "required": ["project_id"],
            },
        },
    }


def is_valid_city(city):
    if city.strip() == "" or len(city) > 50:
        return False
    for letter in city:
        if not letter.isalpha() and letter not in " -":
            return False
    return True


def get_json(url, params):
    response = requests.get(url, params=params, timeout=5)
    response.raise_for_status()
    return response.json()


def get_weather(city):
    if not is_valid_city(city):
        return {"error": "Please give a valid city name."}

    try:
        places = get_json(config.CITY_URL, {"name": city, "count": 1})
        if "results" not in places:
            return {"error": f"City not found: {city}"}
        place = places["results"][0]

        weather = get_json(config.WEATHER_URL, {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,wind_speed_10m,weather_code",
        })["current"]
    except (requests.RequestException, KeyError):
        return {"error": "The weather service is not available right now. Please try again."}

    return {
        "city": place["name"],
        "country": place.get("country", ""),
        "temperature_c": weather["temperature_2m"],
        "wind_kmh": weather["wind_speed_10m"],
        "condition": WEATHER_CODES.get(weather["weather_code"], "Unknown"),
    }


def mentions_weather(question):
    for word in WEATHER_WORDS:
        if word in question.lower():
            return True
    return False


def describe_get_weather():
    return {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather of one city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "Only the city name from the question, for example Jaipur",
                    },
                },
                "required": ["city"],
            },
        },
    }


if __name__ == "__main__":
    print(get_project("HL-2024-017"))
    print(get_project("HL-0000-000"))
    print(get_weather("Jaipur"))
    print(get_weather("Zzqxville"))
    print(get_weather("Jaipur123"))
