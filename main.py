# main.py
import json
from datetime import datetime
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.properties import ObjectProperty, StringProperty, ListProperty
from kivy.clock import Clock
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRectangleFlatButton, MDRaisedButton
from kivymd.uix.list import TwoLineAvatarListItem, ImageLeftWidget, TwoLineListItem, OneLineListItem
from kivymd.uix.card import MDCard
from kivymd.toast import toast
from kivy.storage.jsonstore import JsonStore
import requests
from kivy.network.urlrequest import UrlRequest
from functools import partial
import math


# Класс для работы с геолокацией
class Geolocation:
    def get_location(self, callback):
        """
        Получение текущей геолокации пользователя
        В реальном приложении здесь будет интеграция с GPS
        Для демо используем координаты центра Москвы
        """
        Clock.schedule_once(lambda dt: callback(55.7558, 37.6173), 1)
        return True


# Класс для работы с Яндекс Maps API
class YandexMapsAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://search-maps.yandex.ru/v1/"

    def search_services(self, lat, lon, radius=5000, callback=None):
        """
        Поиск автосервисов рядом с указанными координатами
        """
        params = {
            'apikey': self.api_key,
            'text': 'автосервис|СТО|автомастерская|шиномонтаж',
            'll': f"{lon},{lat}",
            'spn': '0.1,0.1',
            'type': 'biz',
            'lang': 'ru_RU',
            'results': 50
        }

        url = f"{self.base_url}?{'&'.join([f'{k}={v}' for k, v in params.items()])}"

        req = UrlRequest(
            url,
            on_success=lambda req, result: self._process_results(result, lat, lon, callback),
            on_failure=self._on_failure,
            on_error=self._on_error
        )

    def _process_results(self, result, lat, lon, callback):
        """Обработка результатов поиска"""
        services = []

        if 'features' in result:
            for feature in result['features']:
                if 'properties' in feature and 'CompanyMetaData' in feature['properties']:
                    company = feature['properties']['CompanyMetaData']
                    coords = feature['geometry']['coordinates']

                    distance = self._calculate_distance(
                        lat, lon,
                        coords[1], coords[0]
                    )

                    service = {
                        'name': company.get('name', 'Название не указано'),
                        'address': company.get('address', 'Адрес не указан'),
                        'phone': company.get('Phones', [{}])[0].get('formatted', 'Телефон не указан'),
                        'hours': company.get('Hours', {}).get('text', 'Часы работы не указаны'),
                        'coords': {'lat': coords[1], 'lon': coords[0]},
                        'distance': round(distance, 1),
                        'rating': company.get('averageRating', 0),
                        'reviews': company.get('reviews', 0),
                        'categories': [cat['name'] for cat in company.get('Categories', [])]
                    }
                    services.append(service)

        services.sort(key=lambda x: x['distance'])

        if callback:
            callback(services)

    def _calculate_distance(self, lat1, lon1, lat2, lon2):
        """Расчет расстояния между двумя точками"""
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) * math.sin(dlat / 2) +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) * math.sin(dlon / 2))
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c * 1000
        return distance

    def _on_failure(self, req, result):
        print(f"Ошибка запроса: {result}")

    def _on_error(self, req, error):
        print(f"Ошибка соединения: {error}")


# KV language string for UI design
KV = '''
<MenuScreen>:
    BoxLayout:
        orientation: 'vertical'
        spacing: '10dp'
        padding: '20dp'

        MDTopAppBar:
            title: "Карманный механик"
            elevation: 4
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1
            left_action_items: [["menu", lambda x: x]]

        MDFloatLayout:
            size_hint_y: 0.3

            MDSmartTile:
                size_hint: None, None
                size: "300dp", "150dp"
                pos_hint: {"center_x": 0.5, "center_y": 0.5}
                radius: "20dp"
                box_radius: [0, 0, "20dp", "20dp"]
                source: "assets/car_mechanic.jpg"

                MDLabel:
                    text: "Диагностика автомобиля"
                    bold: True
                    font_style: "H5"
                    size_hint_y: None
                    height: self.texture_size[1]
                    theme_text_color: "Custom"
                    text_color: 1, 1, 1, 1
                    pos_hint: {"center_x": 0.5, "center_y": 0.7}

        MDCard:
            orientation: 'vertical'
            padding: '20dp'
            spacing: '15dp'
            size_hint_y: None
            height: self.minimum_height
            radius: [20, 20, 20, 20]
            elevation: 2
            md_bg_color: app.theme_cls.bg_darkest if app.theme_cls.theme_style == 'Dark' else 1, 1, 1, 1

            MDLabel:
                text: "Текущий автомобиль:"
                theme_text_color: "Secondary"
                size_hint_y: None
                height: self.texture_size[1]

            MDLabel:
                id: car_info
                text: root.get_car_info()
                theme_text_color: "Primary"
                font_style: "H5"
                size_hint_y: None
                height: self.texture_size[1]

            MDRectangleFlatButton:
                text: "Выбрать автомобиль"
                pos_hint: {"center_x": 0.5}
                on_release: root.manager.current = 'car_selection'

        GridLayout:
            cols: 2
            spacing: '15dp'
            size_hint_y: None
            height: self.minimum_height

            MDCard:
                orientation: 'vertical'
                padding: '15dp'
                spacing: '10dp'
                size_hint_y: None
                height: "150dp"
                radius: [15, 15, 15, 15]
                elevation: 2
                ripple_behavior: True
                on_release: root.manager.current = 'diagnostic'

                MDIcon:
                    icon: "wrench"
                    size_hint_y: None
                    height: "48dp"
                    font_size: "48dp"
                    halign: "center"
                    theme_text_color: "Custom"
                    text_color: app.theme_cls.primary_color

                MDLabel:
                    text: "Диагностика"
                    font_style: "Subtitle1"
                    halign: "center"
                    size_hint_y: None
                    height: self.texture_size[1]

                MDLabel:
                    text: "Начать диагностику"
                    theme_text_color: "Secondary"
                    halign: "center"
                    font_style: "Caption"
                    size_hint_y: None
                    height: self.texture_size[1]

            MDCard:
                orientation: 'vertical'
                padding: '15dp'
                spacing: '10dp'
                size_hint_y: None
                height: "150dp"
                radius: [15, 15, 15, 15]
                elevation: 2
                ripple_behavior: True
                on_release: root.manager.current = 'history'

                MDIcon:
                    icon: "history"
                    size_hint_y: None
                    height: "48dp"
                    font_size: "48dp"
                    halign: "center"
                    theme_text_color: "Custom"
                    text_color: app.theme_cls.primary_color

                MDLabel:
                    text: "История"
                    font_style: "Subtitle1"
                    halign: "center"
                    size_hint_y: None
                    height: self.texture_size[1]

                MDLabel:
                    text: "Прошлые диагностики"
                    theme_text_color: "Secondary"
                    halign: "center"
                    font_style: "Caption"
                    size_hint_y: None
                    height: self.texture_size[1]

        MDCard:
            orientation: 'vertical'
            padding: '15dp'
            spacing: '10dp'
            size_hint_y: None
            height: self.minimum_height
            radius: [15, 15, 15, 15]
            elevation: 2

            MDLabel:
                text: "Полезные советы"
                font_style: "Subtitle1"
                theme_text_color: "Primary"

            MDLabel:
                text: "• Регулярно проверяйте уровень масла\\n• Следите за давлением в шинах\\n• Проводите ТО каждые 10-15 тыс. км"
                theme_text_color: "Secondary"
                font_style: "Body2"
                size_hint_y: None
                height: self.texture_size[1]

        MDCard:
            orientation: 'vertical'
            padding: '15dp'
            spacing: '10dp'
            size_hint_y: None
            height: self.minimum_height
            radius: [15, 15, 15, 15]
            elevation: 2
            ripple_behavior: True
            on_release: root.manager.current = 'map'

            BoxLayout:
                orientation: 'vertical'
                spacing: '10dp'

                MDIcon:
                    icon: "map"
                    size_hint_y: None
                    height: "48dp"
                    font_size: "48dp"
                    halign: "center"
                    theme_text_color: "Custom"
                    text_color: app.theme_cls.primary_color

                MDLabel:
                    text: "Карта сервисов"
                    font_style: "Subtitle1"
                    halign: "center"
                    size_hint_y: None
                    height: self.texture_size[1]

                MDLabel:
                    text: "Найти ближайшие СТО"
                    theme_text_color: "Secondary"
                    halign: "center"
                    font_style: "Caption"
                    size_hint_y: None
                    height: self.texture_size[1]

        MDRectangleFlatButton:
            text: "Обратная связь"
            icon: "message-text"
            size_hint_y: None
            height: "50dp"
            pos_hint: {"center_x": 0.5}
            on_release: root.manager.current = 'feedback'

<CarSelectionScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "Выбор автомобиля"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        ScrollView:
            MDList:
                id: car_list
                spacing: '10dp'
                padding: '20dp'

<DiagnosticScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "Диагностика"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        MDLabel:
            text: root.current_question
            theme_text_color: "Primary"
            font_style: "H6"
            size_hint_y: None
            height: self.texture_size[1] + 40
            padding: '20dp'
            halign: 'center'

        ScrollView:
            MDList:
                id: options_list
                spacing: '10dp'
                padding: '20dp'

        MDFloatLayout:
            size_hint_y: 0.1
            MDRectangleFlatButton:
                text: "Начать заново"
                pos_hint: {"center_x": 0.5, "center_y": 0.5}
                on_release: root.reset_diagnostic()

<HistoryScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "История диагностик"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            right_action_items: [["delete", lambda x: root.clear_history()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        ScrollView:
            MDList:
                id: history_list
                spacing: '10dp'
                padding: '20dp'

<ResultScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "Результат диагностики"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                spacing: '20dp'
                padding: '20dp'
                adaptive_height: True

                MDCard:
                    orientation: 'vertical'
                    padding: '20dp'
                    spacing: '10dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [15, 15, 15, 15]
                    elevation: 2

                    MDIcon:
                        icon: "car-info"
                        size_hint_y: None
                        height: "48dp"
                        font_size: "48dp"
                        halign: "center"
                        theme_text_color: "Custom"
                        text_color: app.theme_cls.primary_color

                    MDLabel:
                        text: "Автомобиль"
                        font_style: "Caption"
                        theme_text_color: "Secondary"
                        halign: "center"

                    MDLabel:
                        text: root.car_info
                        font_style: "Subtitle1"
                        halign: "center"
                        theme_text_color: "Primary"

                MDCard:
                    orientation: 'vertical'
                    padding: '20dp'
                    spacing: '10dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [15, 15, 15, 15]
                    elevation: 2
                    md_bg_color: app.theme_cls.primary_light

                    MDIcon:
                        icon: "alert"
                        size_hint_y: None
                        height: "48dp"
                        font_size: "48dp"
                        halign: "center"
                        theme_text_color: "Custom"
                        text_color: 1, 1, 1, 1

                    MDLabel:
                        text: "Диагноз"
                        font_style: "Caption"
                        theme_text_color: "Custom"
                        text_color: 1, 1, 1, 1
                        halign: "center"

                    MDLabel:
                        id: diagnosis_label
                        text: root.diagnosis
                        font_style: "H6"
                        halign: "center"
                        theme_text_color: "Custom"
                        text_color: 1, 1, 1, 1

                MDCard:
                    orientation: 'vertical'
                    padding: '20dp'
                    spacing: '10dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [15, 15, 15, 15]
                    elevation: 2

                    MDIcon:
                        icon: "wrench"
                        size_hint_y: None
                        height: "48dp"
                        font_size: "48dp"
                        halign: "center"
                        theme_text_color: "Custom"
                        text_color: app.theme_cls.primary_color

                    MDLabel:
                        text: "Рекомендация"
                        font_style: "Caption"
                        theme_text_color: "Secondary"
                        halign: "center"

                    MDLabel:
                        id: recommendation_label
                        text: root.recommendation
                        font_style: "Body1"
                        halign: "center"

                MDRectangleFlatButton:
                    text: "Новая диагностика"
                    size_hint_y: None
                    height: "50dp"
                    on_release: root.new_diagnostic()

<FeedbackScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "Обратная связь"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                spacing: '25dp'
                padding: '20dp'
                adaptive_height: True

                MDCard:
                    orientation: 'vertical'
                    padding: '25dp'
                    spacing: '20dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [20, 20, 20, 20]
                    elevation: 3

                    MDIcon:
                        icon: "message-star"
                        size_hint_y: None
                        height: "64dp"
                        font_size: "64dp"
                        halign: "center"
                        theme_text_color: "Custom"
                        text_color: app.theme_cls.primary_color

                    MDLabel:
                        text: "Ваше мнение важно для нас!"
                        font_style: "H5"
                        halign: "center"
                        theme_text_color: "Primary"
                        size_hint_y: None
                        height: self.texture_size[1]

                    MDLabel:
                        text: "Поделитесь своими впечатлениями о приложении или предложите новые функции"
                        font_style: "Body1"
                        halign: "center"
                        theme_text_color: "Secondary"
                        size_hint_y: None
                        height: self.texture_size[1]
                        padding: "10dp", "0dp"

                MDCard:
                    orientation: 'vertical'
                    padding: '20dp'
                    spacing: '15dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [15, 15, 15, 15]
                    elevation: 2

                    MDTextField:
                        id: name_field
                        hint_text: "Ваше имя"
                        mode: "rectangle"
                        size_hint_y: None
                        height: "56dp"
                        current_hint_text_color: app.theme_cls.primary_color

                    MDTextField:
                        id: email_field
                        hint_text: "Email (необязательно)"
                        mode: "rectangle"
                        size_hint_y: None
                        height: "56dp"
                        current_hint_text_color: app.theme_cls.primary_color

                    MDTextField:
                        id: feedback_field
                        hint_text: "Ваш отзыв или предложение"
                        mode: "rectangle"
                        multiline: True
                        size_hint_y: None
                        height: "150dp"
                        current_hint_text_color: app.theme_cls.primary_color

                    BoxLayout:
                        orientation: 'horizontal'
                        spacing: '10dp'
                        size_hint_y: None
                        height: "60dp"

                        MDChip:
                            text: "👍 Отлично"
                            pos_hint: {"center_y": 0.5}
                            on_release: root.set_rating("Отлично")

                        MDChip:
                            text: "👌 Хорошо"
                            pos_hint: {"center_y": 0.5}
                            on_release: root.set_rating("Хорошо")

                        MDChip:
                            text: "🔧 Идея"
                            pos_hint: {"center_y": 0.5}
                            on_release: root.set_rating("Предложение")

                    MDLabel:
                        id: rating_label
                        text: "Оценка не выбрана"
                        theme_text_color: "Secondary"
                        font_style: "Caption"
                        size_hint_y: None
                        height: self.texture_size[1]

                MDCard:
                    orientation: 'vertical'
                    padding: '20dp'
                    spacing: '15dp'
                    size_hint_y: None
                    height: self.minimum_height
                    radius: [15, 15, 15, 15]
                    elevation: 2

                    MDLabel:
                        text: "Быстро оцените приложение:"
                        font_style: "Subtitle2"
                        theme_text_color: "Primary"

                    BoxLayout:
                        orientation: 'horizontal'
                        spacing: '10dp'
                        size_hint_y: None
                        height: "50dp"

                        MDFloatingActionButton:
                            id: star_1
                            icon: "star"
                            md_bg_color: app.theme_cls.primary_color if root.rating_value >= 1 else (0.7, 0.7, 0.7, 0.5)
                            on_release: root.set_rating_value(1)

                        MDFloatingActionButton:
                            id: star_2
                            icon: "star"
                            md_bg_color: app.theme_cls.primary_color if root.rating_value >= 2 else (0.7, 0.7, 0.7, 0.5)
                            on_release: root.set_rating_value(2)

                        MDFloatingActionButton:
                            id: star_3
                            icon: "star"
                            md_bg_color: app.theme_cls.primary_color if root.rating_value >= 3 else (0.7, 0.7, 0.7, 0.5)
                            on_release: root.set_rating_value(3)

                        MDFloatingActionButton:
                            id: star_4
                            icon: "star"
                            md_bg_color: app.theme_cls.primary_color if root.rating_value >= 4 else (0.7, 0.7, 0.7, 0.5)
                            on_release: root.set_rating_value(4)

                        MDFloatingActionButton:
                            id: star_5
                            icon: "star"
                            md_bg_color: app.theme_cls.primary_color if root.rating_value >= 5 else (0.7, 0.7, 0.7, 0.5)
                            on_release: root.set_rating_value(5)

                MDRaisedButton:
                    text: "Отправить отзыв"
                    size_hint_y: None
                    height: "50dp"
                    md_bg_color: app.theme_cls.primary_color
                    on_release: root.send_feedback()

                MDRectangleFlatButton:
                    text: "Отмена"
                    size_hint_y: None
                    height: "50dp"
                    on_release: root.back_to_menu()
'''

# KV для экрана карты
MAP_KV = '''
<MapScreen>:
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: "Ближайшие автосервисы"
            elevation: 4
            left_action_items: [["arrow-left", lambda x: root.back_to_menu()]]
            right_action_items: [["refresh", lambda x: root.refresh_services()]]
            md_bg_color: app.theme_cls.primary_color
            specific_text_color: 1, 1, 1, 1

        MDBoxLayout:
            orientation: 'vertical'
            size_hint_y: 0.15
            padding: '10dp'
            spacing: '5dp'

            MDLabel:
                text: "Радиус поиска:"
                theme_text_color: "Secondary"
                size_hint_y: None
                height: self.texture_size[1]

            MDSlider:
                id: radius_slider
                min: 1000
                max: 20000
                value: 5000
                step: 1000
                on_value: root.on_radius_change(self.value)

            MDBoxLayout:
                orientation: 'horizontal'

                MDLabel:
                    text: f"{int(radius_slider.value)} м"
                    theme_text_color: "Primary"
                    size_hint_x: 0.3

                MDSpinner:
                    id: spinner
                    size_hint: None, None
                    size: dp(20), dp(20)
                    active: False
                    pos_hint: {"center_x": 0.5, "center_y": 0.5}

        MDCard:
            orientation: 'vertical'
            size_hint_y: 0.4
            padding: 0
            radius: [0, 0, 0, 0]
            elevation: 0
            md_bg_color: 0.9, 0.9, 0.9, 1

            BoxLayout:
                orientation: 'vertical'
                spacing: '10dp'
                padding: '20dp'

                MDLabel:
                    text: "🗺️ Карта"
                    halign: "center"
                    font_style: "H4"
                    theme_text_color: "Secondary"

                MDLabel:
                    text: "В реальном приложении здесь будет\\nинтерактивная карта с сервисами"
                    halign: "center"
                    theme_text_color: "Secondary"

        ScrollView:
            size_hint_y: 0.45
            MDList:
                id: services_list
                spacing: '10dp'
                padding: '10dp'

        MDBoxLayout:
            size_hint_y: 0.1
            padding: '10dp'

            MDRectangleFlatButton:
                text: "Найти сервисы"
                icon: "map-search"
                on_release: root.search_services()

<ServiceCard>:
    orientation: 'vertical'
    padding: '15dp'
    spacing: '5dp'
    size_hint_y: None
    height: self.minimum_height
    radius: [10, 10, 10, 10]
    elevation: 2
    ripple_behavior: True

    MDBoxLayout:
        orientation: 'horizontal'
        size_hint_y: None
        height: self.minimum_height

        MDIcon:
            icon: "car-wrench"
            size_hint_x: None
            width: "40dp"
            font_size: "32dp"
            theme_text_color: "Custom"
            text_color: app.theme_cls.primary_color

        MDBoxLayout:
            orientation: 'vertical'
            padding: ['5dp', '0dp', '0dp', '0dp']

            MDLabel:
                text: root.name
                font_style: "Subtitle1"
                theme_text_color: "Primary"
                bold: True

            MDLabel:
                text: root.address
                font_style: "Caption"
                theme_text_color: "Secondary"

    MDBoxLayout:
        orientation: 'horizontal'
        size_hint_y: None
        height: "30dp"
        spacing: '10dp'

        MDChip:
            text: f"📍 {root.distance} м"

        MDChip:
            text: f"⭐ {root.rating}"
            icon: "star"

    MDBoxLayout:
        orientation: 'horizontal'
        size_hint_y: None
        height: "30dp"

        MDIcon:
            icon: "phone"
            size_hint_x: None
            width: "30dp"
            font_size: "16dp"

        MDLabel:
            text: root.phone
            font_style: "Body2"

    MDRectangleFlatButton:
        text: "Построить маршрут"
        size_hint_y: None
        height: "40dp"
        on_release: root.build_route()
'''


class MenuScreen(Screen):
    def get_car_info(self):
        app = MDApp.get_running_app()
        if app.current_car:
            return f"{app.current_car['brand']} {app.current_car['model']}"
        return "Не выбран"


class CarSelectionScreen(Screen):
    def on_enter(self):
        self.update_car_list()

    def update_car_list(self):
        self.ids.car_list.clear_widgets()
        app = MDApp.get_running_app()

        for brand, models in app.cars_db.items():
            brand_item = TwoLineListItem(
                text=brand,
                secondary_text=f"{len(models)} моделей",
                divider="Inset"
            )
            self.ids.car_list.add_widget(brand_item)

            for model in models:
                car_item = TwoLineAvatarListItem(
                    text=model,
                    secondary_text=brand,
                    on_release=lambda x, b=brand, m=model: self.select_car(b, m)
                )
                car_item.add_widget(ImageLeftWidget(
                    source="assets/car_icon.png"
                ))
                self.ids.car_list.add_widget(car_item)

    def select_car(self, brand, model):
        app = MDApp.get_running_app()
        app.current_car = {'brand': brand, 'model': model}
        toast(f"Выбран {brand} {model}")
        self.manager.current = 'menu'

    def back_to_menu(self):
        self.manager.current = 'menu'


class DiagnosticScreen(Screen):
    current_question = StringProperty("Выберите проблему:")

    def on_enter(self):
        self.reset_diagnostic()

    def reset_diagnostic(self, *args):
        app = MDApp.get_running_app()
        if not app.current_car:
            toast("Сначала выберите автомобиль")
            self.manager.current = 'menu'
            return

        app.diagnostic_step = 0
        app.user_answers = []
        app.current_diagnostic = {
            'car': app.current_car.copy(),
            'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'questions': [],
            'diagnosis': None,
            'recommendation': None
        }
        self.current_question = "Выберите проблему:"
        self.show_initial_questions()

    def show_initial_questions(self):
        self.ids.options_list.clear_widgets()
        app = MDApp.get_running_app()

        for problem in app.diagnosis_db:
            btn = MDRectangleFlatButton(
                text=problem['question'],
                size_hint_y=None,
                height="60dp",
                on_release=lambda x, p=problem: self.process_question(p, p['follow_ups'][0])
            )
            self.ids.options_list.add_widget(btn)

    def process_question(self, problem, current_node):
        app = MDApp.get_running_app()
        app.current_diagnostic['questions'].append(current_node['question'])
        self.current_question = current_node['question']

        self.ids.options_list.clear_widgets()

        problem_label = TwoLineListItem(
            text="Исходная проблема:",
            secondary_text=problem['question']
        )
        self.ids.options_list.add_widget(problem_label)

        if 'diagnosis' in current_node:
            self.show_result(current_node)
        elif 'follow_up' in current_node:
            self.add_question_buttons(current_node['follow_up'])
        else:
            self.add_yes_no_buttons(current_node)

    def add_question_buttons(self, node):
        self.ids.options_list.add_widget(
            TwoLineListItem(text="Выберите ответ:")
        )

        if 'yes' in node:
            btn_yes = MDRectangleFlatButton(
                text="Да",
                size_hint_y=None,
                height="50dp",
                on_release=lambda x, n=node: self.process_answer(n, 'yes')
            )
            self.ids.options_list.add_widget(btn_yes)

        if 'no' in node:
            btn_no = MDRectangleFlatButton(
                text="Нет",
                size_hint_y=None,
                height="50dp",
                on_release=lambda x, n=node: self.process_answer(n, 'no')
            )
            self.ids.options_list.add_widget(btn_no)

    def add_yes_no_buttons(self, node):
        self.add_question_buttons(node)

    def process_answer(self, node, answer):
        if answer == 'yes' and 'yes' in node:
            next_node = node['yes']
        elif answer == 'no' and 'no' in node:
            next_node = node['no']
        else:
            toast("Не удалось определить следующий шаг")
            return

        if isinstance(next_node, dict) and 'diagnosis' in next_node:
            self.show_result(next_node)
        elif isinstance(next_node, dict) and 'follow_up' in next_node:
            self.process_question(node, next_node['follow_up'])

    def show_result(self, result):
        app = MDApp.get_running_app()
        app.current_diagnostic['diagnosis'] = result['diagnosis']
        app.current_diagnostic['recommendation'] = result['recommendation']

        app.diagnostic_history.append(app.current_diagnostic)
        app.save_history()

        result_screen = self.manager.get_screen('result')
        result_screen.set_result(
            app.current_diagnostic['diagnosis'],
            app.current_diagnostic['recommendation']
        )
        self.manager.current = 'result'

    def back_to_menu(self):
        self.manager.current = 'menu'


class ResultScreen(Screen):
    car_info = StringProperty("")
    diagnosis = StringProperty("")
    recommendation = StringProperty("")

    def on_enter(self):
        app = MDApp.get_running_app()
        if app.current_car:
            self.car_info = f"{app.current_car['brand']} {app.current_car['model']}"

    def set_result(self, diagnosis, recommendation):
        self.diagnosis = diagnosis
        self.recommendation = recommendation

    def new_diagnostic(self):
        self.manager.current = 'diagnostic'

    def back_to_menu(self):
        self.manager.current = 'menu'


class HistoryScreen(Screen):
    def on_enter(self):
        self.update_history()

    def update_history(self):
        self.ids.history_list.clear_widgets()
        app = MDApp.get_running_app()

        if not app.diagnostic_history:
            empty_item = TwoLineListItem(
                text="История пуста",
                secondary_text="Пройдите диагностику, чтобы увидеть историю"
            )
            self.ids.history_list.add_widget(empty_item)
            return

        for session in reversed(app.diagnostic_history[-20:]):
            card = MDCard(
                orientation='vertical',
                padding='15dp',
                spacing='5dp',
                size_hint_y=None,
                height='140dp',
                radius=[15, 15, 15, 15],
                elevation=2
            )

            date_label = MDLabel(
                text=session['date'],
                theme_text_color="Secondary",
                font_style="Caption"
            )
            card.add_widget(date_label)

            car_label = MDLabel(
                text=f"{session['car']['brand']} {session['car']['model']}",
                theme_text_color="Primary",
                font_style="Subtitle2"
            )
            card.add_widget(car_label)

            diagnosis_label = MDLabel(
                text=session['diagnosis'],
                theme_text_color="Custom",
                text_color=app.theme_cls.primary_color,
                font_style="Body1",
                bold=True
            )
            card.add_widget(diagnosis_label)

            self.ids.history_list.add_widget(card)

    def clear_history(self):
        app = MDApp.get_running_app()
        app.diagnostic_history = []
        app.save_history()
        self.update_history()
        toast("История очищена")

    def back_to_menu(self):
        self.manager.current = 'menu'


class FeedbackScreen(Screen):
    rating_value = 0
    selected_rating_text = ""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rating_value = 0
        self.selected_rating_text = ""

    def set_rating(self, rating_text):
        self.selected_rating_text = rating_text
        self.ids.rating_label.text = f"Выбрано: {rating_text}"
        toast(f"Выбрано: {rating_text}")

    def set_rating_value(self, value):
        self.rating_value = value
        self.ids.star_1.md_bg_color = app.theme_cls.primary_color if value >= 1 else (0.7, 0.7, 0.7, 0.5)
        self.ids.star_2.md_bg_color = app.theme_cls.primary_color if value >= 2 else (0.7, 0.7, 0.7, 0.5)
        self.ids.star_3.md_bg_color = app.theme_cls.primary_color if value >= 3 else (0.7, 0.7, 0.7, 0.5)
        self.ids.star_4.md_bg_color = app.theme_cls.primary_color if value >= 4 else (0.7, 0.7, 0.7, 0.5)
        self.ids.star_5.md_bg_color = app.theme_cls.primary_color if value >= 5 else (0.7, 0.7, 0.7, 0.5)
        toast(f"Оценка: {value} звезд")

    def send_feedback(self):
        name = self.ids.name_field.text.strip()
        feedback = self.ids.feedback_field.text.strip()

        if not name:
            name = "Аноним"

        if not feedback:
            toast("Пожалуйста, напишите отзыв")
            return

        self.show_success_dialog()

    def show_success_dialog(self):
        dialog = MDDialog(
            title="Спасибо за отзыв!",
            text="Ваше мнение помогает нам становиться лучше",
            buttons=[
                MDFlatButton(
                    text="Вернуться в меню",
                    on_release=lambda x: self.close_dialog_and_return(x)
                )
            ]
        )
        dialog.open()
        self.dialog = dialog

    def close_dialog_and_return(self, instance):
        self.dialog.dismiss()
        self.ids.name_field.text = ""
        self.ids.email_field.text = ""
        self.ids.feedback_field.text = ""
        self.ids.rating_label.text = "Оценка не выбрана"
        self.rating_value = 0
        self.selected_rating_text = ""
        self.manager.current = 'menu'

    def back_to_menu(self):
        self.manager.current = 'menu'


class ServiceCard(MDCard):
    def __init__(self, service_data, **kwargs):
        super().__init__(**kwargs)
        self.service_data = service_data
        self.name = service_data['name']
        self.address = service_data['address']
        self.phone = service_data['phone']
        self.distance = service_data['distance']
        self.rating = service_data.get('rating', 0)

    def build_route(self):
        toast(f"Маршрут до {self.name}")


class MapScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.geolocation = Geolocation()
        self.current_lat = None
        self.current_lon = None
        self.current_radius = 5000

    def on_enter(self):
        self.get_location()

    def get_location(self):
        self.show_spinner(True)
        self.geolocation.get_location(self.on_location_received)

    def on_location_received(self, lat, lon):
        self.current_lat = lat
        self.current_lon = lon
        self.show_spinner(False)
        self.search_services()

    def on_radius_change(self, value):
        self.current_radius = int(value)

    def search_services(self):
        if not self.current_lat or not self.current_lon:
            toast("Не удалось определить местоположение")
            return

        self.show_spinner(True)
        self.clear_services()

        app = MDApp.get_running_app()
        app.yandex_maps.search_services(
            self.current_lat,
            self.current_lon,
            self.current_radius,
            self.on_services_found
        )

    def on_services_found(self, services):
        self.show_spinner(False)

        if not services:
            self.show_no_services_message()
            return

        self.display_services(services)

    def display_services(self, services):
        self.ids.services_list.clear_widgets()

        for service in services[:20]:
            card = ServiceCard(service)
            self.ids.services_list.add_widget(card)

    def show_no_services_message(self):
        self.ids.services_list.clear_widgets()
        message = MDLabel(
            text="Автосервисы не найдены\nПопробуйте увеличить радиус поиска",
            halign="center",
            theme_text_color="Secondary",
            size_hint_y=None,
            height="100dp"
        )
        self.ids.services_list.add_widget(message)

    def clear_services(self):
        self.ids.services_list.clear_widgets()

    def show_spinner(self, active):
        self.ids.spinner.active = active

    def refresh_services(self):
        self.search_services()

    def back_to_menu(self):
        self.manager.current = 'menu'


class CarMechanicApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_hue = "600"

        # Инициализация API Яндекс Карт
        self.yandex_api_key = "2e8b2b1f-843f-417a-a681-86d5048fdc9a"
        self.yandex_maps = YandexMapsAPI(self.yandex_api_key)

        # Загружаем историю
        self.store = JsonStore('mechanic_history.json')
        self.load_history()

        # Инициализируем переменные
        self.current_car = None
        self.diagnostic_history = []
        self.current_diagnostic = None
        self.diagnostic_step = 0
        self.user_answers = []

        # База данных автомобилей
        self.cars_db = {
            "Toyota": ["Camry", "Corolla", "RAV4", "Land Cruiser", "Prius"],
            "Honda": ["Civic", "Accord", "CR-V", "Pilot", "Fit"],
            "Ford": ["Focus", "Mondeo", "Kuga", "Fusion", "Explorer"],
            "BMW": ["X5", "3 Series", "5 Series", "X3", "7 Series"],
            "Mercedes": ["E-Class", "C-Class", "S-Class", "GLC", "GLE"],
            "Audi": ["A4", "A6", "Q5", "Q7", "TT"],
            "Volkswagen": ["Golf", "Passat", "Tiguan", "Polo", "Jetta"],
            "Hyundai": ["Solaris", "Elantra", "Tucson", "Santa Fe", "Creta"],
            "Kia": ["Rio", "Sportage", "Sorento", "Ceed", "Optima"],
            "Renault": ["Logan", "Sandero", "Duster", "Kaptur", "Megan"],
            "Lada": ["Vesta", "Granta", "Largus", "Niva", "X-Ray"],
            "Nissan": ["Qashqai", "X-Trail", "Juke", "Almera", "Terrano"],
            "Mazda": ["CX-5", "6", "3", "CX-9", "MX-5"],
            "Skoda": ["Octavia", "Rapid", "Kodiaq", "Fabia", "Superb"],
            "Chevrolet": ["Niva", "Lacetti", "Cruze", "Aveo", "Captiva"]
        }

        # База знаний для диагностики
        self.diagnosis_db = [
            {
                "id": "engine_noise",
                "question": "🚗 Слышен посторонний звук в области двигателя",
                "icon": "engine",
                "follow_ups": [
                    {
                        "question": "Звук усиливается при нажатии на газ?",
                        "yes": {
                            "diagnosis": "Стук гидрокомпенсаторов",
                            "recommendation": "⚠️ Проверьте уровень и состояние масла. Возможно, требуется замена масла или промывка системы. При продолжении стука - замена гидрокомпенсаторов."
                        },
                        "no": {
                            "question": "Звук похож на свист?",
                            "yes": {
                                "diagnosis": "Проблема с ремнем генератора",
                                "recommendation": "🔧 Проверьте натяжение ремня генератора. Возможно, ремень изношен или проскальзывает. Рекомендуется замена ремня."
                            },
                            "no": {
                                "diagnosis": "Стук в клапанном механизме",
                                "recommendation": "⚙️ Требуется регулировка тепловых зазоров клапанов. Обратитесь в сервис для регулировки."
                            }
                        }
                    }
                ]
            },
            {
                "id": "brake_noise",
                "question": "🔊 Слышен скрип или скрежет при торможении",
                "icon": "brake",
                "follow_ups": [
                    {
                        "question": "Звук появляется только на холодных тормозах?",
                        "yes": {
                            "diagnosis": "Влажность или конденсат на тормозах",
                            "recommendation": "💧 Это нормально в сырую погоду. Если звук не проходит после нескольких торможений, проверьте колодки."
                        },
                        "no": {
                            "question": "Слышен металлический скрежет?",
                            "yes": {
                                "diagnosis": "Критический износ колодок",
                                "warning": "КРАСНЫЙ УРОВЕНЬ ОПАСНОСТИ",
                                "diagnosis": "Износ колодок до металла",
                                "recommendation": "🚨 НЕМЕДЛЕННО замените тормозные колодки! Возможно повреждение тормозных дисков."
                            },
                            "no": {
                                "diagnosis": "Износ или загрязнение колодок",
                                "recommendation": "🧹 Проверьте состояние колодок, очистите направляющие суппортов. Возможна замена колодок."
                            }
                        }
                    }
                ]
            },
            {
                "id": "engine_start",
                "question": "⚡ Двигатель плохо заводится или не заводится",
                "icon": "engine-start",
                "follow_ups": [
                    {
                        "question": "Слышен щелчок стартера?",
                        "yes": {
                            "question": "Приборы тускнеют при попытке завести?",
                            "yes": {
                                "diagnosis": "Разряжен аккумулятор",
                                "recommendation": "🔋 Попробуйте прикурить от другого автомобиля или зарядите аккумулятор. Проверьте клеммы."
                            },
                            "no": {
                                "diagnosis": "Проблема со стартером",
                                "recommendation": "⚙️ Возможно, неисправно втягивающее реле или сам стартер. Требуется диагностика электрика."
                            }
                        },
                        "no": {
                            "question": "Крутит ли стартер двигатель?",
                            "yes": {
                                "diagnosis": "Проблемы с топливом или зажиганием",
                                "recommendation": "⛽ Проверьте наличие топлива, свечи зажигания и катушки. Возможно, забит топливный фильтр."
                            },
                            "no": {
                                "diagnosis": "Стартер не работает",
                                "recommendation": "🔧 Проверьте реле стартера, предохранители и проводку. Требуется осмотр электриком."
                            }
                        }
                    }
                ]
            },
            {
                "id": "vibration",
                "question": "📳 Появилась вибрация при движении",
                "icon": "vibration",
                "follow_ups": [
                    {
                        "question": "Вибрация усиливается с ростом скорости?",
                        "yes": {
                            "question": "Вибрация чувствуется на руле?",
                            "yes": {
                                "diagnosis": "Дисбаланс передних колес",
                                "recommendation": "⚖️ Требуется балансировка колес. Также проверьте состояние шин и давление."
                            },
                            "no": {
                                "diagnosis": "Дисбаланс задних колес или кардана",
                                "recommendation": "🛞 Проверьте балансировку задних колес, состояние крестовины кардана (если есть)."
                            }
                        },
                        "no": {
                            "question": "Вибрация при торможении?",
                            "yes": {
                                "diagnosis": "Деформация тормозных дисков",
                                "recommendation": "🛑 Тормозные диски повело от перегрева. Требуется проточка или замена дисков."
                            },
                            "no": {
                                "diagnosis": "Проблемы с двигателем или подушками",
                                "recommendation": "🔍 Проверьте подушки двигателя, свечи зажигания, форсунки. Возможен пропуск зажигания."
                            }
                        }
                    }
                ]
            }
        ]

        Builder.load_string(KV)
        Builder.load_string(MAP_KV)

        sm = ScreenManager()
        sm.add_widget(MenuScreen(name='menu'))
        sm.add_widget(CarSelectionScreen(name='car_selection'))
        sm.add_widget(DiagnosticScreen(name='diagnostic'))
        sm.add_widget(ResultScreen(name='result'))
        sm.add_widget(HistoryScreen(name='history'))
        sm.add_widget(FeedbackScreen(name='feedback'))
        sm.add_widget(MapScreen(name='map'))

        return sm

    def load_history(self):
        if self.store.exists('sessions'):
            self.diagnostic_history = self.store.get('sessions')['sessions']

    def save_history(self):
        self.store.put('sessions', sessions=self.diagnostic_history)


if __name__ == '__main__':
    CarMechanicApp().run()


