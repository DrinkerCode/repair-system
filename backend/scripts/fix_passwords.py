"""
Script to fix password hashes in the database
Run this after inserting test data from SQL file
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.user import User

def fix_passwords():
    """Update all user passwords with correct hashes"""
    app = create_app()
    
    with app.app_context():
        print("Fixing password hashes...")
        
        # Update admin passwords
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            admin.set_password('admin123')
            print(f"Updated admin: {admin.username}")
        
        # Update student passwords
        students = User.query.filter_by(role='student').all()
        for student in students:
            student.set_password('student123')
            print(f"Updated student: {student.username}")
        
        # Update worker passwords
        workers = User.query.filter_by(role='worker').all()
        for worker in workers:
            worker.set_password('worker123')
            print(f"Updated worker: {worker.username}")
        
        db.session.commit()
        print("\nAll passwords updated successfully!")
        print("\nLogin credentials:")
        print("Admin: admin1 / admin123")
        print("Student: student1 / student123")
        print("Worker: worker1 / worker123")

if __name__ == '__main__':
    fix_passwords()
