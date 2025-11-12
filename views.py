from django.conf import settings
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
import requests
from datetime import datetime, timedelta


# =====================
# 🧠 Страница ассистента
# =====================

def assistant_page(request):
    return render(request, 'Shym/HTML/assistant.html')


# Храним контекст для каждой сессии
SESSION_STORAGE = {}


def get_nasa_weather_for_assistant(city="Shymkent"):
    """Получает погоду через OpenWeatherMap (более надежный вариант)"""
    try:
        # Сначала пробуем OpenWeatherMap
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&units=metric&lang=ru&appid=66e7aaf26922f9fb4853e537b1b5342e"

        print(f"Weather URL: {url}")

        response = requests.get(url, timeout=10)
        print(f"Weather Response Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"Weather Data: {json.dumps(data, indent=2)[:300]}")

            return {
                "temperature": round(data['main']['temp'], 1),
                "feels_like": round(data['main']['feels_like'], 1),
                "humidity": round(data['main']['humidity'], 1),
                "wind_speed": round(data['wind']['speed'], 1),
                "description": data['weather'][0]['description'],
                "pressure": round(data['main']['pressure'] * 0.75, 0),  # hPa в мм рт.ст
                "city": data['name']
            }

        print("OpenWeather не вернул данные")
        return None

    except Exception as e:
        print(f"Ошибка Weather API: {e}")
        import traceback
        traceback.print_exc()
        return None


@csrf_exempt
def assistant_api(request):
    """API для общения с ИИ ассистентом"""
    try:
        data = json.loads(request.body)
        user_msg = data.get('message', '').strip()
        session_id = data.get('session_id', 'default')

        if not user_msg:
            return JsonResponse({"error": "Пустое сообщение"}, status=400)

        # Получаем или создаем историю для сессии
        if session_id not in SESSION_STORAGE:
            SESSION_STORAGE[session_id] = []

        chat_history = SESSION_STORAGE[session_id]

        # Получаем данные о погоде
        weather_data = get_nasa_weather_for_assistant()

        # Формируем контекст для ассистента
        weather_context = ""
        if weather_data:
            weather_context = f"""
Актуальные данные о погоде в городе {weather_data['city']}:
- Температура: {weather_data['temperature']}°C (ощущается как {weather_data['feels_like']}°C)
- Описание: {weather_data['description']}
- Влажность: {weather_data['humidity']}%
- Скорость ветра: {weather_data['wind_speed']} м/с
- Давление: {weather_data['pressure']} мм рт. ст.

Используй эти данные для ответов о погоде!
"""
        else:
            weather_context = "К сожалению, актуальные данные о погоде временно недоступны."

        system_prompt = f"""Ты — умный погодный ассистент проекта о погоде в Шымкенте.

{weather_context}

Твои задачи:
1. Отвечай на вопросы о погоде, используя АКТУАЛЬНЫЕ данные выше
2. Если спрашивают "какая погода", "какая температура" - используй данные выше
3. Отвечай кратко и по делу (максимум 3-4 предложения)
4. Будь дружелюбным и полезным
5. Отвечай только на русском языке
6. Помни предыдущие сообщения в этой сессии

ВАЖНО: Если у тебя есть данные о погоде выше - ОБЯЗАТЕЛЬНО используй их в ответе!"""

        # Добавляем сообщение пользователя
        chat_history.append({"role": "user", "content": user_msg})

        # Ограничиваем историю последними 20 сообщениями
        if len(chat_history) > 20:
            chat_history = chat_history[-20:]

        # Формируем запрос к OpenAI
        messages = [
            {"role": "system", "content": system_prompt},
            *chat_history
        ]

        print(f"Отправляем запрос в OpenAI с {len(messages)} сообщениями")

        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-4o-mini",
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 300
            },
            timeout=30
        )

        print(f"OpenAI Response Status: {response.status_code}")

        if response.status_code != 200:
            error_text = response.text
            print(f"OpenAI Error: {error_text}")
            return JsonResponse({
                "error": f"Ошибка OpenAI API: {response.status_code}"
            }, status=500)

        result = response.json()
        answer = result["choices"][0]["message"]["content"]

        print(f"OpenAI Answer: {answer[:100]}...")

        # Добавляем ответ ассистента в историю
        chat_history.append({"role": "assistant", "content": answer})

        # Сохраняем историю
        SESSION_STORAGE[session_id] = chat_history

        return JsonResponse({
            "reply": answer,
            "weather_data": weather_data
        })

    except json.JSONDecodeError:
        return JsonResponse({"error": "Неверный формат JSON"}, status=400)
    except requests.exceptions.Timeout:
        return JsonResponse({"error": "Таймаут запроса к OpenAI"}, status=504)
    except Exception as e:
        print(f"Ошибка ассистента: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": f"Внутренняя ошибка: {str(e)}"}, status=500)


# =====================
# 🌦 Основные страницы
# =====================

def index(request):
    return render(request, 'Shym/HTML/Weather application.html')


def pollen(request):
    return render(request, 'Shym/HTML/pollen.html')


def weather_10days(request):
    return render(request, 'Shym/HTML/the_weather_for_10days.html')


def uv_index(request):
    return render(request, 'Shym/HTML/UV_Index.html')


def weather_month(request):
    return render(request, 'Shym/HTML/weather_month.html')


# =====================
# 🚀 NASA API
# =====================

def get_nasa_data(request):
    """Получает картинку дня от NASA"""
    try:
        url = f"https://api.nasa.gov/planetary/apod?api_key={settings.NASA_API_KEY}"
        response = requests.get(url, timeout=10)
        return JsonResponse(response.json())
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_nasa_weather(request):
    """Получает погоду через NASA POWER API"""
    try:
        latitude = 42.3154
        longitude = 69.5869

        # NASA имеет задержку, берем данные за прошлые дни
        end_date = (datetime.now() - timedelta(days=2)).strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=7)).strftime("%Y%m%d")

        url = (
            f"https://power.larc.nasa.gov/api/temporal/daily/point"
            f"?parameters=T2M,RH2M,PRECTOTCORR,WS2M"
            f"&community=RE"
            f"&longitude={longitude}"
            f"&latitude={latitude}"
            f"&start={start_date}"
            f"&end={end_date}"
            f"&format=JSON"
        )

        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()

        if "properties" not in data or "parameter" not in data["properties"]:
            return JsonResponse({"error": "NASA не вернул данные"}, status=500)

        params = data["properties"]["parameter"]
        result = {
            "temperature": params.get("T2M", {}),
            "humidity": params.get("RH2M", {}),
            "precipitation": params.get("PRECTOTCORR", {}),
            "wind_speed": params.get("WS2M", {})
        }

        return JsonResponse(result)

    except requests.exceptions.RequestException as e:
        return JsonResponse({"error": f"Ошибка запроса к NASA API: {e}"}, status=500)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)