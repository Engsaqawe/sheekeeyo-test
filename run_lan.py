"""Run a phone-accessible preview on the local network, without the debugger."""
import os

from app import create_app

app = create_app()
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('LAN_PORT', '5001')),
            debug=False, use_reloader=False)
