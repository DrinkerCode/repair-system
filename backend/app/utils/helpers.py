import os
from werkzeug.utils import secure_filename
from flask import current_app

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def save_uploaded_file(file, folder='uploads'):
    """
    Save uploaded file and return file path
    
    Args:
        file: FileStorage object
        folder: Subfolder within UPLOAD_FOLDER
        
    Returns:
        str: Relative file path or None if failed
    """
    if not file or not allowed_file(file.filename):
        return None
    
    filename = secure_filename(file.filename)
    
    # Add timestamp to avoid filename conflicts
    import time
    timestamp = int(time.time())
    name, ext = os.path.splitext(filename)
    filename = f"{name}_{timestamp}{ext}"
    
    # Create directory if not exists
    upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], folder)
    os.makedirs(upload_folder, exist_ok=True)
    
    filepath = os.path.join(upload_folder, filename)
    file.save(filepath)
    
    # Return relative path
    return os.path.join(folder, filename)

def delete_file(file_path):
    """Delete file from filesystem"""
    full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], file_path)
    if os.path.exists(full_path):
        os.remove(full_path)
        return True
    return False
