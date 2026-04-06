from flask_login import UserMixin
from extensions import db
from datetime import datetime

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # donor, hospital, admin
    blood_type = db.Column(db.String(10), nullable=True) # Specific to donors

class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hospital_name = db.Column(db.String(100), nullable=False)
    blood_type = db.Column(db.String(10), nullable=False)
    units_requested = db.Column(db.Integer, default=1)
    units_fulfilled = db.Column(db.Integer, default=0)
    status = db.Column(db.String(50), default="Pending") # Pending, Approved, Rejected, Completed
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class DonationRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('blood_request.id'))
    donor_name = db.Column(db.String(100))
    blood_type = db.Column(db.String(10))
    units_donated = db.Column(db.Integer)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    block_index = db.Column(db.Integer)
    block_hash = db.Column(db.String(255))