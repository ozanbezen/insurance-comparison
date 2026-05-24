import os
import sys
from app import create_app

if __name__ == '__main__':
    app = create_app()
    port = app.config['PORT']
    print(f"Sigorta Dashboard API running on http://localhost:{port}")
    print(f"Environment: {app.config['ENV']}")
    app.run(host='0.0.0.0', port=port, debug=app.config['DEBUG'])
