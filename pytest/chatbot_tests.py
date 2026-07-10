import json
from unittest.mock import MagicMock, patch

import pytest
from django.urls import reverse


@pytest.mark.django_db
class TestChatbotEndpoint:
    def test_get_method_not_allowed(self, client):
        response = client.get(reverse('chatbot:chat_message'))
        assert response.status_code == 405

    def test_empty_message_returns_400(self, client):
        response = client.post(
            reverse('chatbot:chat_message'),
            data=json.dumps({'message': '', 'history': []}),
            content_type='application/json',
        )
        assert response.status_code == 400

    def test_invalid_json_returns_400(self, client):
        response = client.post(
            reverse('chatbot:chat_message'),
            data='ceci n\'est pas du json',
            content_type='application/json',
        )
        assert response.status_code == 400

    def test_missing_api_key_returns_fallback_message(self, client, settings):
        settings.OPENAI_API_KEY = ''
        response = client.post(
            reverse('chatbot:chat_message'),
            data=json.dumps({'message': 'Bonjour', 'history': []}),
            content_type='application/json',
        )
        assert response.status_code == 200
        data = response.json()
        assert 'reply' in data
        assert 'pas configur' in data['reply'].lower()

    def test_successful_call_returns_openai_reply(self, client, settings):
        settings.OPENAI_API_KEY = 'sk-fake-key-for-test'

        fake_response = MagicMock()
        fake_response.choices = [MagicMock(message=MagicMock(content='Réponse simulée du bot.'))]

        with patch('openai.resources.chat.completions.Completions.create',
                   return_value=fake_response) as mock_create:
            response = client.post(
                reverse('chatbot:chat_message'),
                data=json.dumps({'message': 'Quels sont vos délais de livraison ?', 'history': []}),
                content_type='application/json',
            )

        assert response.status_code == 200
        assert response.json()['reply'] == 'Réponse simulée du bot.'
        assert mock_create.called

    def test_api_failure_returns_graceful_fallback(self, client, settings):
        settings.OPENAI_API_KEY = 'sk-fake-key-for-test'

        with patch('openai.resources.chat.completions.Completions.create',
                   side_effect=Exception('Erreur simulée')):
            response = client.post(
                reverse('chatbot:chat_message'),
                data=json.dumps({'message': 'Bonjour', 'history': []}),
                content_type='application/json',
            )

        assert response.status_code == 200
        data = response.json()
        assert 'erreur' in data['reply'].lower()

    def test_system_prompt_includes_catalog_context(self, client, settings, category, product):
        settings.OPENAI_API_KEY = 'sk-fake-key-for-test'

        fake_response = MagicMock()
        fake_response.choices = [MagicMock(message=MagicMock(content='ok'))]

        with patch('openai.resources.chat.completions.Completions.create',
                   return_value=fake_response) as mock_create:
            client.post(
                reverse('chatbot:chat_message'),
                data=json.dumps({'message': 'Bonjour', 'history': []}),
                content_type='application/json',
            )

        sent_messages = mock_create.call_args.kwargs['messages']
        system_message = sent_messages[0]['content']
        assert category.name in system_message
        assert product.name in system_message

    def test_history_is_forwarded_and_trimmed(self, client, settings):
        settings.OPENAI_API_KEY = 'sk-fake-key-for-test'
        long_history = [
            {'role': 'user', 'content': f'message {i}'} for i in range(20)
        ]

        fake_response = MagicMock()
        fake_response.choices = [MagicMock(message=MagicMock(content='ok'))]

        with patch('openai.resources.chat.completions.Completions.create',
                   return_value=fake_response) as mock_create:
            client.post(
                reverse('chatbot:chat_message'),
                data=json.dumps({'message': 'dernier message', 'history': long_history}),
                content_type='application/json',
            )

        sent_messages = mock_create.call_args.kwargs['messages']
        # 1 message système + au plus MAX_HISTORY_MESSAGES + 1 message utilisateur final
        assert len(sent_messages) <= 1 + 10 + 1
