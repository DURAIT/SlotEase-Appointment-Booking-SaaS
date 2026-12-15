from app.models import Appointment, Business, User, WorkingHour


def present_user(user: User) -> dict:
    return {"id": user.id, "email": user.email, "role": user.role}


def present_business(business: Business) -> dict:
    return {
        "id": business.id,
        "name": business.name,
        "slug": business.slug,
        "phone": business.phone,
        "plan": business.plan,
    }


def present_appointment(appointment: Appointment) -> dict:
    return {
        "id": appointment.id,
        "service_id": appointment.service_id,
        "service_name": appointment.service.name,
        "duration_min": appointment.service.duration_min,
        "price": appointment.service.price,
        "customer_name": appointment.customer.name,
        "customer_phone": appointment.customer.phone,
        "start_time": appointment.start_time,
        "end_time": appointment.end_time,
        "status": appointment.status,
    }


def present_hours(row: WorkingHour) -> dict:
    return {
        "weekday": row.weekday,
        "open_time": row.open_time.strftime("%H:%M"),
        "close_time": row.close_time.strftime("%H:%M"),
    }
