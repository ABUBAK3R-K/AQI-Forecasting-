from flask import Blueprint, jsonify, request, render_template, redirect, url_for, flash, make_response
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import csv
import io

from . import db
from .models import User, Alert
from .config import Config
from .ml_model import predict_aqi
from .notifier import broadcast_alert
from .translator import translate_text
from .data_scheduler import get_scheduler_status, force_data_fetch


bp = Blueprint("main", __name__)


def _personalized_recommendation(aqi_value: float, user: User) -> str:
    if aqi_value >= 300:
        base = "Hazardous AQI. Avoid all outdoor activity."
    elif aqi_value >= 200:
        base = "Very unhealthy AQI. Stay indoors and use air purifiers if possible."
    elif aqi_value >= 150:
        base = "Unhealthy AQI. Reduce outdoor activities."
    elif aqi_value >= 100:
        base = "Moderate to unhealthy for sensitive groups. Limit outdoor exposure."
    else:
        base = "Air quality is acceptable."

    if (user.age and user.age < 12) or (user.age and user.age >= 65):
        extra = " Stay indoors, avoid exposure."
    elif user.health_condition and user.health_condition.lower() in {"asthma", "copd", "heart"}:
        extra = " Carry inhaler/meds and avoid outdoor exercise."
    else:
        extra = " Limit outdoor activity tomorrow."
    return base + extra


@bp.route("/predict", methods=["GET"])
def predict():
    config = Config()
    aqi_24 = predict_aqi(24, config)
    aqi_48 = predict_aqi(48, config)
    return jsonify({"aqi_24h": round(aqi_24, 2), "aqi_48h": round(aqi_48, 2)})


@bp.route("/alerts", methods=["POST", "GET"])
def alerts():
    config = Config()
    threshold = config.SAFE_AQI_THRESHOLD
    aqi_24 = predict_aqi(24, config)
    aqi_48 = predict_aqi(48, config)
    crossed = max(aqi_24, aqi_48) >= threshold

    users = User.query.all()
    notifications = []
    if crossed and users:
        for user in users:
            msg_en = f"Forecast AQI may exceed {threshold}. 24h: {aqi_24:.0f}, 48h: {aqi_48:.0f}. " + _personalized_recommendation(max(aqi_24, aqi_48), user)
            msg_local = translate_text(msg_en, user.language, config)
            
            # Save alert to database
            alert = Alert(
                user_id=user.id,
                aqi_level=max(aqi_24, aqi_48),
                message=msg_local,
                status="pending"
            )
            db.session.add(alert)
            
            if user.phone:
                res = broadcast_alert(msg_local, [user.phone], config)
                # Update alert status based on result
                if res.get("status") == "ok":
                    alert.status = "sent"
                    alert.notification_provider = res.get("provider", "unknown")
                else:
                    alert.status = "failed"
            else:
                res = {"status": "skipped", "reason": "no phone"}
                alert.status = "skipped"
            
            notifications.append({"user": user.id, "language": user.language, "result": res})
        
        # Commit all alerts to database
        db.session.commit()

    return jsonify({
        "threshold": threshold,
        "aqi_24h": round(aqi_24, 2),
        "aqi_48h": round(aqi_48, 2),
        "alert_triggered": crossed,
        "notifications": notifications,
    })


# Web routes
@bp.route("/")
def index():
    """Home page"""
    return render_template("main/index.html")


@bp.route("/dashboard")
@login_required
def dashboard():
    """User dashboard"""
    return render_template("main/dashboard.html")


@bp.route("/admin")
@login_required
def admin():
    """Admin panel - requires admin role"""
    if not current_user.is_admin():
        flash("Access denied. Admin privileges required.", "error")
        return redirect(url_for("main.dashboard"))
    return render_template("main/admin.html")


# API routes
@bp.route("/users", methods=["POST"])
def create_user():
    """Create user via API (legacy endpoint)"""
    data = request.get_json(force=True, silent=True) or {}
    name = data.get("name")
    phone = data.get("phone")
    language = data.get("language", "en")
    age = data.get("age")
    health = data.get("health_condition")
    if not name or not phone:
        return jsonify({"error": "name and phone required"}), 400
    user = User(name=name, phone=phone, language=language, age=age, health_condition=health)
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id, "name": user.name}), 201


# Admin API routes
@bp.route("/api/admin/users")
@login_required
def admin_users():
    """Get all users for admin panel"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    users = User.query.all()
    return jsonify({
        "users": [{
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "phone": user.phone,
            "age": user.age,
            "health_condition": user.health_condition,
            "language": user.language,
            "role": user.role,
            "created_at": user.created_at.isoformat(),
            "is_active": user.is_active
        } for user in users],
        "total_users": len(users)
    })


@bp.route("/api/admin/alerts")
@login_required
def admin_alerts():
    """Get recent alerts for admin panel"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    # Get alerts from the last 7 days
    week_ago = datetime.utcnow() - timedelta(days=7)
    alerts = Alert.query.filter(Alert.timestamp >= week_ago).order_by(Alert.timestamp.desc()).limit(50).all()
    
    # Count alerts sent today
    today = datetime.utcnow().date()
    alerts_today = Alert.query.filter(db.func.date(Alert.timestamp) == today).count()
    
    return jsonify({
        "alerts": [{
            "id": alert.id,
            "user_name": alert.user.name,
            "aqi_level": alert.aqi_level,
            "message": alert.message,
            "status": alert.status,
            "notification_provider": alert.notification_provider,
            "timestamp": alert.timestamp.isoformat()
        } for alert in alerts],
        "alerts_today": alerts_today
    })


@bp.route("/api/admin/export-users")
@login_required
def admin_export_users():
    """Export users as CSV"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    users = User.query.all()
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['ID', 'Name', 'Email', 'Phone', 'Age', 'Health Condition', 'Language', 'Role', 'Created At', 'Active'])
    
    # Write data
    for user in users:
        writer.writerow([
            user.id,
            user.name,
            user.email,
            user.phone or '',
            user.age or '',
            user.health_condition or '',
            user.language,
            user.role,
            user.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'Yes' if user.is_active else 'No'
        ])
    
    # Create response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=users_export_{datetime.now().strftime("%Y%m%d")}.csv'
    
    return response


@bp.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@login_required
def admin_delete_user(user_id):
    """Delete a user (admin only)"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    user = User.query.get_or_404(user_id)
    
    # Don't allow deleting the current user
    if user.id == current_user.id:
        return jsonify({"error": "Cannot delete your own account"}), 400
    
    try:
        # Delete associated alerts first
        Alert.query.filter_by(user_id=user_id).delete()
        
        # Delete user
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({"success": True, "message": "User deleted successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# Data management API routes
@bp.route("/api/data/status")
@login_required
def data_status():
    """Get data scheduler status"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    status = get_scheduler_status()
    return jsonify(status)


@bp.route("/api/data/fetch", methods=["POST"])
@login_required
def force_data_fetch_endpoint():
    """Force immediate data fetch"""
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    success = force_data_fetch()
    if success:
        return jsonify({"success": True, "message": "Data fetch initiated successfully"})
    else:
        return jsonify({"success": False, "message": "Data fetch failed"}), 500


