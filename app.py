from flask import Flask, request, jsonify
import requests
import datetime
import os

app = Flask(__name__)

# TikTok конфигурация
TT_EVENT_BY_STATUS = {
    'BOT_START': 'ViewContent',
    'CHANNEL_SUBSCRIBE': 'Subscribe',
    'DIALOG_START': 'Contact',
    'FIRST_DEPOSIT': 'CompletePayment'
}


@app.route('/tiktok-postback', methods=['GET', 'POST'])
def tiktok_postback():
    try:
        p = request.values
        access_token = p.get('access_token', '').strip()
        pixel_code = p.get('pixel_code', '').strip()
        status_raw = p.get('status', '').strip()
        event = TT_EVENT_BY_STATUS.get(status_raw, 'ViewContent')
        ttclid = p.get('ttclid', p.get('sub_id1', '')).strip()

        if not access_token or not pixel_code:
            return 'Missing access_token or pixel_code', 400

        payload = {
            'pixel_code': pixel_code,
            'event': event,
            'event_time': datetime.datetime.utcnow().isoformat() + 'Z',
            'context': {
                'ad': {'callback': ttclid},
                'user': {
                    'ip': request.headers.get('X-Forwarded-For', request.remote_addr),
                    'user_agent': request.headers.get('User-Agent')
                }
            }
        }

        headers = {
            'Content-Type': 'application/json',
            'Access-Token': access_token
        }

        response = requests.post(
            'https://business-api.tiktok.com/open_api/v1.3/pixel/track/',
            json=payload,
            headers=headers,
            timeout=10
        )

        if response.json().get('code') == 0:
            return 'OK', 200
        return f'TikTok error: {response.text}', 502

    except Exception as e:
        return 'Error', 500


# Facebook конфигурация
FB_EVENT_BY_STATUS = {
    'BOT_START': 'Lead',
    'CHANNEL_SUBSCRIBE': 'Subscribe',
    'DIALOG_START': 'Contact',
    'FIRST_DEPOSIT': 'Purchase'
}


@app.route('/fb-postback', methods=['GET', 'POST'])
def fb_postback():
    try:
        p = request.values
        access_token = p.get('access_token', '').strip()
        pixel_id = p.get('pixel_id', '').strip()
        fbclid = p.get('fbclid', '').strip()
        status_raw = p.get('status', '').strip()
        event_name = FB_EVENT_BY_STATUS.get(status_raw, 'Lead')

        if not all([access_token, pixel_id, fbclid]):
            return 'Missing access_token, pixel_id or fbclid', 400

        ts = int(datetime.datetime.utcnow().timestamp())
        fbc = f'fb.1.{ts}.{fbclid}'

        payload = {
            'data': [{
                'event_name': event_name,
                'event_time': ts,
                'action_source': 'website',
                'user_data': {'fbc': fbc}
            }]
        }

        url = f'https://graph.facebook.com/v18.0/{pixel_id}/events'
        params = {'access_token': access_token}

        response = requests.post(
            url,
            json=payload,
            params=params,
            timeout=10
        )

        if response.json().get('events_received', 0) >= 1:
            return 'OK', 200
        return f'FB error: {response.text}', 502

    except Exception as e:
        return 'Error', 500


@app.route('/')
def index():
    return 'postbacks ok', 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=port)