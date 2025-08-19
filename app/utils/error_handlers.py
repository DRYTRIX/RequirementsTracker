from flask import render_template, request, jsonify
from werkzeug.exceptions import HTTPException
import logging

def is_xhr_request():
    """Check if the request is an XHR/AJAX request"""
    return (request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 
            request.headers.get('Accept', '').startswith('application/json'))

def register_error_handlers(app):
    """Register error handlers for the application"""
    
    @app.errorhandler(400)
    def bad_request(error):
        """Handle 400 Bad Request errors"""
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': 'Bad Request', 'message': str(error)}), 400
        return render_template('errors/400.html'), 400
    
    @app.errorhandler(403)
    def forbidden(error):
        """Handle 403 Forbidden errors"""
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': 'Forbidden', 'message': 'Access denied'}), 403
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 Not Found errors"""
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': 'Not Found', 'message': 'Resource not found'}), 404
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 Internal Server Error"""
        app.logger.error(f'Server Error: {error}')
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': 'Internal Server Error', 'message': 'An unexpected error occurred'}), 500
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        """Handle unhandled exceptions"""
        app.logger.error(f'Unhandled Exception: {error}')
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': 'Internal Server Error', 'message': 'An unexpected error occurred'}), 500
        return render_template('errors/generic.html'), 500
    
    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        """Handle HTTP exceptions"""
        app.logger.warning(f'HTTP Exception: {error}')
        if is_xhr_request() or request.path.startswith('/api/'):
            return jsonify({'error': error.name, 'message': error.description}), error.code
        return render_template('errors/generic.html', error=error), error.code
