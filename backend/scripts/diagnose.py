"""
Diagnostic script to check database and JWT configuration
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.extensions import db
from app.models.user import User
from flask_jwt_extended import create_access_token

def diagnose():
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("DIAGNOSTIC REPORT")
        print("=" * 60)
        
        # Check users
        print("\n1. Users in database:")
        users = User.query.all()
        print(f"   Total users: {len(users)}")
        
        for user in users[:5]:  # Show first 5
            print(f"   - ID: {user.id}, Username: {user.username}, Role: {user.role}")
        
        if len(users) > 5:
            print(f"   ... and {len(users) - 5} more users")
        
        # Check student1 specifically
        print("\n2. Checking student1:")
        student1 = User.query.filter_by(username='student1').first()
        if student1:
            print(f"   Found: ID={student1.id}, Role={student1.role}")
            
            # Test password
            test_password = student1.check_password('student123')
            print(f"   Password check (student123): {test_password}")
            
            # Test JWT token creation
            try:
                token = create_access_token(identity=int(student1.id))
                print(f"   JWT Token created successfully")
                print(f"   Token (first 50 chars): {token[:50]}...")
            except Exception as e:
                print(f"   JWT Token creation failed: {e}")
        else:
            print("   student1 NOT FOUND in database!")
        
        # Check repair requests
        print("\n3. Repair requests:")
        from app.models.repair import RepairRequest
        total_requests = RepairRequest.query.count()
        print(f"   Total requests: {total_requests}")
        
        if total_requests > 0:
            sample = RepairRequest.query.first()
            print(f"   Sample request ID: {sample.id}, Student ID: {sample.student_id}")
        
        print("\n" + "=" * 60)
        
        if not student1:
            print("WARNING: student1 not found! Run insert_test_data.sql")
        elif not test_password:
            print("WARNING: Password check failed! Run fix_passwords.py")
        else:
            print("All checks passed!")
        
        print("=" * 60)

if __name__ == '__main__':
    diagnose()
