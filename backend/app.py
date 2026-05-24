"""
Flask Application - Sigorta Dashboard API
"""
import os
import tempfile
from functools import wraps
from flask import Flask, jsonify, request, session, send_from_directory
from flask_session import Session
from config import config
from services.pdfParser import PDFParserService
from services.cacheService import CacheService
from services.comparisonService import ComparisonService
from utils.validators import Validators

STATIC_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')


def create_app():
    os.makedirs(STATIC_FOLDER, exist_ok=True)

    app = Flask(__name__, static_folder=STATIC_FOLDER, static_url_path='')

    env = os.getenv('NODE_ENV', 'development')
    app.config.from_object(config.get(env, config['default']))

    Session(app)

    def login_required(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not session.get('authenticated'):
                return jsonify({'error': 'Unauthorized', 'code': 'AUTH_REQUIRED'}), 401
            return f(*args, **kwargs)
        return decorated

    # ── Auth ──────────────────────────────────────────────────────────

    @app.route('/api/auth/login', methods=['POST'])
    def login():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'error': 'Invalid request body'}), 400
        password = data.get('password', '')
        if password == app.config.get('APP_PASSWORD', ''):
            session.permanent = True
            session['authenticated'] = True
            return jsonify({'success': True}), 200
        return jsonify({'error': 'Geçersiz şifre'}), 401

    @app.route('/api/auth/logout', methods=['POST'])
    def logout():
        session.clear()
        return jsonify({'success': True}), 200

    @app.route('/api/auth/check', methods=['GET'])
    def check_auth():
        return jsonify({'authenticated': bool(session.get('authenticated'))}), 200

    # ── Health ────────────────────────────────────────────────────────

    @app.route('/health', methods=['GET'])
    def health_check():
        from datetime import datetime
        return jsonify({'status': 'OK', 'timestamp': datetime.utcnow().isoformat() + 'Z'}), 200

    # ── Policies ──────────────────────────────────────────────────────

    @app.route('/api/policies/upload', methods=['POST'])
    @login_required
    def upload_policy():
        try:
            policy_name = request.form.get('policyName', '').strip()
            file = request.files.get('file')

            if not policy_name:
                return jsonify({'error': 'Missing policyName'}), 400
            if not file:
                return jsonify({'error': 'Missing file'}), 400
            if not file.filename.lower().endswith('.pdf'):
                return jsonify({'error': 'Only PDF files are accepted'}), 400

            name_validation = Validators.validate_policy_name(policy_name)
            if not name_validation['valid']:
                return jsonify({'error': 'Invalid policy name', 'errors': name_validation['errors']}), 400

            if CacheService.policy_exists(session, policy_name):
                return jsonify({'error': 'Bu isimde bir poliçe zaten mevcut', 'policyName': policy_name}), 409

            tmp_fd, tmp_path = tempfile.mkstemp(suffix='.pdf')
            try:
                os.close(tmp_fd)
                file.save(tmp_path)
                parsed_policy = PDFParserService.parse_policy_pdf(tmp_path, policy_name)
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

            validation = PDFParserService.validate_parsed_policy(parsed_policy)
            if not validation['valid']:
                return jsonify({'error': 'PDF ayrıştırma başarısız', 'errors': validation['errors']}), 400

            cached_policy = CacheService.add_policy(session, policy_name, parsed_policy['data'])

            return jsonify({
                'success': True,
                'policy': {
                    'policyName': cached_policy['policyName'],
                    'fieldCount': len(cached_policy['data']),
                    'uploadedAt': cached_policy['uploadedAt']
                }
            }), 201

        except Exception as e:
            return jsonify({'error': 'Poliçe yüklenemedi', 'message': str(e)}), 400

    @app.route('/api/policies/compare', methods=['POST'])
    @login_required
    def compare_policies():
        try:
            data = request.get_json(silent=True)
            if not data:
                return jsonify({'error': 'Invalid JSON'}), 400

            policy_names = data.get('policyNames')
            selected_titles = data.get('selectedTitles')

            if not policy_names or not isinstance(policy_names, list) or len(policy_names) < 2:
                return jsonify({'error': 'En az 2 poliçe adı gerekli'}), 400

            policies = []
            for name in policy_names:
                policy = CacheService.get_policy(session, name)
                if not policy:
                    return jsonify({'error': 'Poliçe bulunamadı', 'policyName': name}), 404
                policies.append(policy)

            comparison = ComparisonService.compare_policies(policies, selected_titles)
            summary = ComparisonService.get_comparison_summary(comparison)

            return jsonify({
                'success': True,
                'comparison': {
                    'policyNames': comparison['policyNames'],
                    'totalTitles': comparison['titleCount'],
                    'differentTitles': summary['differentTitles'],
                    'sameTitles': summary['sameTitles'],
                    'differencesPercentage': summary['differencesPercentage']
                },
                'data': comparison['comparisonData'],
                'summary': summary
            }), 200

        except Exception as e:
            return jsonify({'error': 'Karşılaştırma başarısız', 'message': str(e)}), 400

    @app.route('/api/policies', methods=['GET'])
    @login_required
    def get_all_policies():
        try:
            policies = CacheService.get_policies(session)
            policies_list = [{
                'policyName': p['policyName'],
                'fieldCount': len(p['data']),
                'uploadedAt': p['uploadedAt']
            } for p in policies]
            return jsonify({'success': True, 'policies': policies_list}), 200
        except Exception as e:
            return jsonify({'error': 'Poliçeler alınamadı', 'message': str(e)}), 500

    @app.route('/api/policies/metadata/titles', methods=['GET'])
    @login_required
    def get_titles():
        try:
            titles = PDFParserService.load_valid_titles()
            return jsonify({'success': True, 'titles': titles}), 200
        except Exception as e:
            return jsonify({'error': 'Başlıklar alınamadı', 'message': str(e)}), 500

    @app.route('/api/policies/<policy_name>', methods=['GET'])
    @login_required
    def get_policy(policy_name):
        try:
            policy = CacheService.get_policy(session, policy_name)
            if not policy:
                return jsonify({'error': 'Poliçe bulunamadı', 'policyName': policy_name}), 404
            return jsonify({
                'success': True,
                'policy': {
                    'policyName': policy['policyName'],
                    'data': policy['data'],
                    'uploadedAt': policy['uploadedAt'],
                    'fieldCount': len(policy['data'])
                }
            }), 200
        except Exception as e:
            return jsonify({'error': 'Poliçe alınamadı', 'message': str(e)}), 500

    @app.route('/api/policies/<policy_name>', methods=['DELETE'])
    @login_required
    def delete_policy(policy_name):
        try:
            deleted = CacheService.delete_policy(session, policy_name)
            if not deleted:
                return jsonify({'error': 'Poliçe bulunamadı', 'policyName': policy_name}), 404
            return jsonify({'success': True}), 200
        except Exception as e:
            return jsonify({'error': 'Poliçe silinemedi', 'message': str(e)}), 500

    # ── SPA Fallback ──────────────────────────────────────────────────

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_spa(path):
        if path.startswith('api/') or path == 'health':
            return jsonify({'error': 'Not found'}), 404
        static_file = os.path.join(STATIC_FOLDER, path)
        if path and os.path.isfile(static_file):
            return send_from_directory(STATIC_FOLDER, path)
        index_path = os.path.join(STATIC_FOLDER, 'index.html')
        if os.path.isfile(index_path):
            return send_from_directory(STATIC_FOLDER, 'index.html')
        return jsonify({'message': 'Frontend not built yet. Run: cd frontend && npm run build'}), 200

    # ── Error Handlers ────────────────────────────────────────────────

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Not found'}), 404
        return serve_spa(request.path.lstrip('/'))

    @app.errorhandler(500)
    def server_error(error):
        return jsonify({'error': 'Internal Server Error'}), 500

    return app


app = create_app()

if __name__ == '__main__':
    port = app.config['PORT']
    print(f"Sigorta Dashboard http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=app.config['DEBUG'])
