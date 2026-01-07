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
        
        provider = data.get('provider', 'openai')
        model = data.get('model', None)
        # DPI is optional - if not provided, will be auto-calculated
        dpi = data.get('dpi')
        if dpi is not None:
            dpi = int(dpi)
        quality = int(data.get('quality', 100))
        temperature = float(data.get('temperature', 0.3))
        
        # Prepare provider kwargs
        # API keys are read from environment variables only (security)
        provider_kwargs = {
            'temperature': temperature
        }
        
        if model:
            provider_kwargs['model'] = model
        
        # API keys are handled via environment variables, not from request
        # This is more secure - keys never leave the server
        
        if provider == 'local':
            provider_kwargs['base_url'] = data.get('ollama_url', 'http://localhost:11434')
        
        # Generate unique filename
        import hashlib
        import time
        filename_hash = hashlib.md5(f"{description}{time.time()}".encode()).hexdigest()[:12]
        output_filename = f"generated_{filename_hash}.png"
        output_path = app.config['UPLOAD_FOLDER'] / output_filename
        
        # Generate image
        generator = TikZImageGenerator(
            provider_name=provider,
            **provider_kwargs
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
                'provider': provider,
                'model': model or 'default',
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
        'anthropic': bool(os.getenv('ANTHROPIC_API_KEY'))
    }
    
    return jsonify({
        'status': 'ok',
        'dependencies': checks,
        'api_keys': api_keys
    })


@app.route('/api/providers', methods=['GET'])
def get_providers():
    """Get available LLM providers and their default models."""
    providers = {
        'openai': {
            'name': 'OpenAI',
            'default_model': 'gpt-5.2',
            'models': ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo', 'gpt-5.2'],
            'requires_api_key': True
        },
        'anthropic': {
            'name': 'Anthropic Claude',
            'default_model': 'claude-3-opus-20240229',
            'models': ['claude-3-opus-20240229', 'claude-3-sonnet-20240229', 'claude-3-haiku-20240307'],
            'requires_api_key': True
        },
        'local': {
            'name': 'Local (Ollama)',
            'default_model': 'llama2',
            'models': ['llama2', 'mistral', 'codellama'],
            'requires_api_key': False
        }
    }
    return jsonify({'success': True, 'data': providers})


if __name__ == '__main__':
    # Check for API keys
    has_openai = bool(os.getenv('OPENAI_API_KEY'))
    has_anthropic = bool(os.getenv('ANTHROPIC_API_KEY'))
    
    if not has_openai and not has_anthropic:
        print("⚠️  Warning: No API keys found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variables.")
        print("   You can still use the local provider if Ollama is running.")
    
    print("🚀 Starting TikZ Image Generator Web App...")
    print("📝 Open http://localhost:8080 in your browser")
    print("🔍 Health check: http://localhost:8080/api/health")
    
    app.run(debug=True, host='127.0.0.1', port=8080)
