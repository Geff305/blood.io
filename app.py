import hashlib
import json
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response

app = Flask(__name__)
app.secret_key = 'bloodchain_final_2026'

# --- BLOCKCHAIN & DATA STORAGE ---
class BloodChain:
    def __init__(self):
        self.file_path = "ledger.json"
        self.users = {
            "admin": {"password": "123", "role": "admin", "name": "Dr. Kiboko", "last_seen": "Online"}
        }
        self.requests = []
        self.donations = []
        
        # Load existing chain or start new
        if os.path.exists(self.file_path):
            self.load_chain()
        else:
            self.chain = [{
                "index": 1, 
                "timestamp": str(datetime.now()),
                "data": "Genesis Block - System Online",
                "previous_hash": "0", 
                "hash": "8b000000000000000000000000000000"
            }]
            self.save_chain()

    def save_chain(self):
        with open(self.file_path, 'w') as f:
            json.dump(self.chain, f, indent=4)

    def load_chain(self):
        try:
            with open(self.file_path, 'r') as f:
                self.chain = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.chain = [] # Safety fallback

    def hash_block(self, block_string):
        return hashlib.sha256(block_string.encode()).hexdigest()

    def mint_block(self, data):
        previous_block = self.chain[-1]
        new_index = previous_block['index'] + 1
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Simple Block Structure
        block_content = f"{new_index}{timestamp}{data}{previous_block['hash']}"
        new_hash = self.hash_block(block_content)
        
        new_block = {
            "index": new_index,
            "timestamp": timestamp,
            "data": data,
            "previous_hash": previous_block['hash'],
            "hash": new_hash
        }
        self.chain.append(new_block)
        self.save_chain() # Save to disk after every new block
        return new_block

# Global instance of the blockchain
bc = BloodChain()

# --- ROUTES ---

@app.route('/')
def home():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/register', methods=['POST'])
def register():
    role = request.form.get('role')
    username = request.form.get('username').lower()
    password = request.form.get('password')
    
    if username in bc.users:
        flash("Username already exists.", "danger")
        return redirect(url_for('home'))

    user_data = {
        "password": password, 
        "role": role, 
        "name": username,
        "last_seen": datetime.now().strftime('%H:%M:%S')
    }
    
    if role == 'donor':
        user_data.update({
            "phone": request.form.get('phone'),
            "blood_type": request.form.get('blood_type')
        })
    
    bc.users[username] = user_data
    flash("Registration successful! Please login.", "success")
    return redirect(url_for('home'))

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username').lower()
    password = request.form.get('password')
    
    user = bc.users.get(username)
    if user and user['password'] == password:
        session['username'] = username
        session['role'] = user['role']
        session['blood_type'] = user.get('blood_type', 'N/A')
        
        bc.users[username]['last_seen'] = "Just Now"
        return redirect(url_for('dashboard'))
    
    flash("Invalid credentials.", "danger")
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'username' not in session: 
        return redirect(url_for('home'))
    
    role = session['role']
    user = session['username']
    
    bc.users[user]['last_seen'] = datetime.now().strftime('%H:%M:%S')

    if role == 'admin':
        inventory = {"A+": 0, "A-": 0, "B+": 0, "B-": 0, "O+": 0, "O-": 0, "AB+": 0, "AB-": 0}
        for d in bc.donations:
            inventory[d['type']] += int(d['units'])
            
        return render_template('admin_dashboard.html', 
                               ledger=bc.chain, 
                               all_requests=bc.requests, 
                               inventory=inventory,
                               nodes=bc.users)
    
    elif role == 'hospital':
        my_requests = [r for r in bc.requests if r['hospital'] == user]
        return render_template('hospital_dashboard.html', 
                               ledger=bc.chain, 
                               requests=my_requests,
                               user=user)
    
    elif role == 'donor':
        my_history = [d for d in bc.donations if d['donor'] == user]
        matching_reqs = [
            r for r in bc.requests 
            if r['status'] == 'Approved' and r['blood_type'] == session['blood_type']
        ]
        return render_template('donor_dashboard.html', history=my_history, available=matching_reqs)

@app.route('/submit_request', methods=['POST'])
def submit_request():
    if session.get('role') != 'hospital': 
        return redirect(url_for('home'))
    
    new_req = {
        "id": len(bc.requests) + 1,
        "hospital": session['username'],
        "blood_type": request.form.get('blood_type'),
        "units": request.form.get('units'),
        "status": "Pending",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    bc.requests.append(new_req)
    bc.mint_block(f"REQ #{new_req['id']}: {new_req['hospital']} requested {new_req['units']} units of {new_req['blood_type']}")
    flash("Request submitted and recorded on Ledger.", "info")
    return redirect(url_for('dashboard'))

@app.route('/admin_action/<int:req_id>/<action>')
def admin_action(req_id, action):
    if session.get('role') != 'admin': 
        return redirect(url_for('home'))
    
    for r in bc.requests:
        if r['id'] == req_id:
            r['status'] = "Approved" if action == 'approve' else "Rejected"
            bc.mint_block(f"ADMIN: Request #{req_id} from {r['hospital']} {action.upper()}")
            break
    return redirect(url_for('dashboard'))

@app.route('/donate/<int:req_id>', methods=['POST'])
def donate(req_id):
    if session.get('role') != 'donor': 
        return redirect(url_for('home'))
    
    units_donated = request.form.get('units_to_donate', 1)
    req = next((r for r in bc.requests if r['id'] == req_id), None)
    
    if req and req['blood_type'] == session['blood_type']:
        donation_record = {
            "donor": session['username'],
            "hospital": req['hospital'],
            "units": units_donated,
            "type": session['blood_type'],
            "date": datetime.now().strftime('%Y-%m-%d')
        }
        bc.donations.append(donation_record)
        bc.mint_block(f"DONATION: {session['username']} gave {units_donated} units to {req['hospital']}")
        flash(f"Donation of {units_donated} units recorded on Blockchain!", "success")
    else:
        flash("Error: Blood type mismatch.", "danger")
        
    return redirect(url_for('dashboard'))

@app.route('/ledger_explorer')
def ledger_explorer():
    return render_template('ledger_explorer.html', ledger=bc.chain)

@app.route('/download_ledger')
def download_ledger():
    if session.get('role') != 'admin':
        return redirect(url_for('home'))
    data = json.dumps(bc.chain, indent=4)
    return Response(data, mimetype='application/json', headers={'Content-Disposition': 'attachment;filename=bloodchain_ledger.json'})

@app.route('/logout')
def logout():
    if 'username' in session:
        user = session['username']
        if user in bc.users:
            bc.users[user]['last_seen'] = "Offline"
    session.clear()
    return redirect(url_for('home'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)