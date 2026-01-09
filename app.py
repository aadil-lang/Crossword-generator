"""Flask web server for TikZ Image Generator - Backend API."""

import os
import json
import logging
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from tikz_generator import TikZImageGenerator
from tikz_generator.exceptions import TikZGeneratorError, ConfigurationError, DependencyError

# Load environment variables from .env file
# Use absolute path to ensure .env is found regardless of working directory
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)  # Enable CORS for API endpoints

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Use /tmp for serverless/containerized environments, or current directory for traditional hosting
if os.getenv('RAILWAY_ENVIRONMENT') or os.getenv('DYNO') or os.getenv('FLY_APP_NAME'):
    # Railway, Heroku, or Fly.io - use /tmp (writable in containers)
    app.config['UPLOAD_FOLDER'] = Path('/tmp/outputs')
    app.config['HISTORY_FILE'] = Path('/tmp/history.json')
else:
    # Local development or traditional hosting
    app.config['UPLOAD_FOLDER'] = Path('static/outputs')
    app.config['HISTORY_FILE'] = Path('data/history.json')

app.config['UPLOAD_FOLDER'].mkdir(parents=True, exist_ok=True)
app.config['HISTORY_FILE'].parent.mkdir(parents=True, exist_ok=True)

# Allowed extensions
ALLOWED_EXTENSIONS = {'png'}


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_history():
    """Load generation history."""
    if app.config['HISTORY_FILE'].exists():
        try:
            with open(app.config['HISTORY_FILE'], 'r') as f:
                return json.load(f)
        except:
            return []
    return []


def save_history(history):
    """Save generation history."""
    try:
        with open(app.config['HISTORY_FILE'], 'w') as f:
            json.dump(history, f, indent=2)
    except Exception as e:
        logger.warning(f"Failed to save history: {e}")


def add_to_history(entry):
    """Add entry to history (keep last 50)."""
    history = load_history()
    history.insert(0, entry)
    # Keep only last 50 entries
    history = history[:50]
    save_history(history)


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def generate_image():
    """Generate image from description."""
    try:
        data = request.get_json()
        
        if not data or 'description' not in data:
            return jsonify({'error': 'Missing description'}), 400
        
        description = data['description'].strip()
        if not description:
            return jsonify({'error': 'Description cannot be empty'}), 400
        
        provider_name = data.get('provider', 'openai')
        model = data.get('model', 'gpt-5.2')
        # DPI is optional - if not provided, will be auto-calculated
        dpi = data.get('dpi')
        if dpi is not None:
            dpi = int(dpi)
        quality = int(data.get('quality', 100))
        temperature = float(data.get('temperature', 0.3))
        
        # Generate unique filename
        import hashlib
        import time
        filename_hash = hashlib.md5(f"{description}{time.time()}".encode()).hexdigest()[:12]
        output_filename = f"generated_{filename_hash}.png"
        output_path = app.config['UPLOAD_FOLDER'] / output_filename
        
        # Generate image
        generator = TikZImageGenerator(
            provider_name=provider_name,
            model=model,
            temperature=temperature
        )
        
        try:
            start_time = datetime.now()
            result = generator.generate_image(
                description=description,
                output_path=str(output_path),
                dpi=dpi,
                quality=quality,
                border="50pt",
                verbose=False
            )
            
            # Handle both old and new return formats for backward compatibility
            if len(result) == 3:
                png_path, tikz_code, latex_doc = result
            else:
                png_path, tikz_code = result
                latex_doc = None
            
            generation_time = (datetime.now() - start_time).total_seconds()
            
            generator.cleanup()
            
            # Add to history
            history_entry = {
                'id': filename_hash,
                'description': description,
                'provider': provider_name,
                'model': model or 'gpt-5.2',
                'dpi': dpi,
                'image_url': f'/api/images/{output_filename}',
                'tikz_code': tikz_code,
                'latex_document': latex_doc,  # Add full LaTeX document
                'filename': output_filename,
                'timestamp': datetime.now().isoformat(),
                'generation_time': round(generation_time, 2)
            }
            add_to_history(history_entry)
            
            return jsonify({
                'success': True,
                'data': history_entry
            })
            
        except Exception as e:
            generator.cleanup()
            raise
        
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        return jsonify({'error': f'Configuration error: {str(e)}'}), 400
    except DependencyError as e:
        logger.error(f"Dependency error: {e}")
        return jsonify({'error': f'Dependency error: {str(e)}'}), 500
    except TikZGeneratorError as e:
        logger.error(f"Generation error: {e}")
        return jsonify({'error': f'Generation error: {str(e)}'}), 500
    except Exception as e:
        logger.exception("Unexpected error")
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500


@app.route('/api/images/<filename>')
def serve_image(filename):
    """Serve generated images."""
    file_path = app.config['UPLOAD_FOLDER'] / filename
    if file_path.exists() and allowed_file(filename):
        return send_file(file_path, mimetype='image/png')
    return jsonify({'error': 'File not found'}), 404


@app.route('/api/history', methods=['GET'])
def get_history():
    """Get generation history."""
    history = load_history()
    return jsonify({
        'success': True,
        'data': history,
        'count': len(history)
    })


@app.route('/api/history/<history_id>', methods=['GET'])
def get_history_item(history_id):
    """Get specific history item."""
    history = load_history()
    item = next((h for h in history if h['id'] == history_id), None)
    if item:
        return jsonify({'success': True, 'data': item})
    return jsonify({'error': 'History item not found'}), 404


@app.route('/api/history/<history_id>', methods=['DELETE'])
def delete_history_item(history_id):
    """Delete history item and associated image."""
    history = load_history()
    item = next((h for h in history if h['id'] == history_id), None)
    
    if not item:
        return jsonify({'error': 'History item not found'}), 404
    
    # Delete image file
    image_path = app.config['UPLOAD_FOLDER'] / item['filename']
    if image_path.exists():
        try:
            image_path.unlink()
        except Exception as e:
            logger.warning(f"Failed to delete image: {e}")
    
    # Remove from history
    history = [h for h in history if h['id'] != history_id]
    save_history(history)
    
    return jsonify({'success': True, 'message': 'Item deleted'})


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    checks = {
        'pdflatex': False,
        'imagemagick': False,
        'pdftoppm': False
    }
    
    try:
        from tikz_generator.latex_compiler import check_pdflatex_available
        checks['pdflatex'] = check_pdflatex_available()
    except:
        pass
    
    try:
        from tikz_generator.image_converter import check_imagemagick_available, check_pdftoppm_available
        checks['imagemagick'] = check_imagemagick_available()
        checks['pdftoppm'] = check_pdftoppm_available()
    except:
        pass
    
    # Check API keys
    api_keys = {
        'openai': bool(os.getenv('OPENAI_API_KEY')),
        'gemini': bool(os.getenv('GOOGLE_API_KEY'))
    }
    
    return jsonify({
        'status': 'ok',
        'dependencies': checks,
        'api_keys': api_keys
    })


if __name__ == '__main__':
    # Check for API keys
    has_openai = bool(os.getenv('OPENAI_API_KEY'))
    has_gemini = bool(os.getenv('GOOGLE_API_KEY'))
    
    if not has_openai and not has_gemini:
        print("⚠️  Warning: No API key found. Set OPENAI_API_KEY or GOOGLE_API_KEY environment variable.")
        print("   OpenAI: https://platform.openai.com/api-keys")
        print("   Gemini: https://makersuite.google.com/app/apikey")
    
    # Get port from environment variable or use default
    port = int(os.getenv('PORT', 8080))
    # Use 0.0.0.0 for containerized deployments, 127.0.0.1 for local development
    host = os.getenv('HOST', '0.0.0.0' if os.getenv('RAILWAY_ENVIRONMENT') or os.getenv('DYNO') or os.getenv('FLY_APP_NAME') else '127.0.0.1')
    # Disable debug mode in production
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    print("🚀 Starting TikZ Image Generator Web App...")
    print(f"📝 Server running on {host}:{port}")
    print(f"🔍 Health check: http://localhost:{port}/api/health")
    
    app.run(debug=debug_mode, host=host, port=port)
