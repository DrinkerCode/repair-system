"""
Reset password for specific user
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.user import User

def reset_password(username, new_password):
    app = create_app()
    
    with app.app_context():
        user = User.query.filter_by(username=username).first()
        if not user:
            print(f"User '{username}' not found!")
            return
        
        user.set_password(new_password)
        db.session.commit()
        print(f"Password for '{username}' has been reset to: {new_password}")

if __name__ == '__main__':
    if len(sys.argv) == 3:
        reset_password(sys.argv[1], sys.argv[2])
    else:
        print("Usage: python reset_password.py <username> <new_password>")
        print("Example: python reset_password.py thaddock 123456")
