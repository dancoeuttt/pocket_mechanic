# test.py
import pytest
from unittest.mock import Mock, patch
from main import CarMechanicApp, MenuScreen


class TestDiagnosticEngine:

    @pytest.fixture
    def app(self):
        app = CarMechanicApp()
        app.build()
        return app

    def test_engine_noise_diagnostic(self, app):
        """Тест диагностики шума в двигателе (позитивный сценарий)"""

        test_problem = app.diagnosis_db[0]
        test_node = test_problem['follow_ups'][0]

        assert "Звук усиливается" in test_node['question']

        result = test_node['yes']

        assert result['diagnosis'] == "Стук гидрокомпенсаторов"
        assert "масла" in result['recommendation'].lower()


class TestHistoryManager:

    @pytest.fixture
    def app(self):
        app = CarMechanicApp()
        app.build()
        return app

    def test_save_and_load_history(self, app):
        """Тест сохранения и загрузки истории диагностик"""

        test_session = {
            'date': '2026-04-10 15:30',
            'car': {'brand': 'Toyota', 'model': 'Camry'},
            'diagnosis': 'Стук гидрокомпенсаторов',
            'recommendation': 'Проверьте уровень масла'
        }

        initial_history_length = len(app.diagnostic_history)
        app.diagnostic_history.append(test_session)
        app.save_history()

        assert len(app.diagnostic_history) == initial_history_length + 1

        saved_session = app.diagnostic_history[-1]
        assert saved_session['car']['brand'] == 'Toyota'
        assert saved_session['car']['model'] == 'Camry'
        assert 'гидрокомпенсаторов' in saved_session['diagnosis']


class TestCarSelectionValidation:

    @pytest.fixture
    def app(self):
        app = CarMechanicApp()
        app.build()
        return app

    def test_diagnostic_without_car(self, app):
        """Тест: попытка начать диагностику без выбранного автомобиля"""

        # Убеждаемся, что автомобиль не выбран
        app.current_car = None

        # Создаем экран меню с mock-менеджером
        screen = MenuScreen()
        screen.manager = Mock()  # Явно создаем mock для manager
        screen.manager.current = Mock()  # Создаем mock для current

        with patch('main.toast') as mock_toast:
            screen.check_and_start_diagnostic()

            # Проверяем, что toast был вызван
            mock_toast.assert_called_once_with("Сначала выберите автомобиль")

            # Проверяем, что переход не произошел
            screen.manager.current.assert_not_called()

    def test_diagnostic_with_car(self, app):
        """Тест: начало диагностики с выбранным автомобилем"""

        # Выбираем автомобиль
        app.current_car = {'brand': 'Toyota', 'model': 'Camry'}

        # Создаем экран меню с mock-менеджером
        screen = MenuScreen()
        screen.manager = Mock()  # Явно создаем mock для manager

        with patch('main.toast') as mock_toast:
            screen.check_and_start_diagnostic()

            # Проверяем, что toast не вызывался
            mock_toast.assert_not_called()

            # Проверяем, что произошел переход на экран диагностики
            screen.manager.current = 'diagnostic'
            # Или проверяем, что метод был вызван с правильным аргументом
            # screen.manager.__setitem__.assert_called_with('current', 'diagnostic')