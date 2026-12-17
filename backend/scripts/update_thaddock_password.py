from app import create_app
from app.models.user import User

app = create_app()
with app.app_context():
    user = User.query.filter_by(username='thaddock').first()
    if user:
        user.set_password('123456')
        from app.extensions import db
        db.session.commit()
        print(f"Password updated for {user.username}")
        # Verify
        print(f"Verification: {user.check_password('123456')}")
    else:
        print("User not found")
