from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_contact_messages(
    request: Request,
    db: Session,
):

    query = db.query(models.ContactMessages)

    contact_messages_all = query.all()
    contact_messages_all = (
        [new_data.to_dict() for new_data in contact_messages_all]
        if contact_messages_all
        else contact_messages_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"contact_messages_all": contact_messages_all},
    }
    return res


async def get_contact_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContactMessages)
    query = query.filter(and_(models.ContactMessages.id == id))

    contact_messages_one = query.first()

    contact_messages_one = (
        (
            contact_messages_one.to_dict()
            if hasattr(contact_messages_one, "to_dict")
            else vars(contact_messages_one)
        )
        if contact_messages_one
        else contact_messages_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"contact_messages_one": contact_messages_one},
    }
    return res


async def post_contact_messages(
    request: Request,
    db: Session,
    raw_data: schemas.PostContactMessages,
):
    sender_name: str = raw_data.sender_name
    sender_email: str = raw_data.sender_email
    subject: str = raw_data.subject
    message_body: str = raw_data.message_body
    status: str = raw_data.status
    email_notification_sent: Union[int, float] = raw_data.email_notification_sent
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "status": status,
        "subject": subject,
        "sender_name": sender_name,
        "message_body": message_body,
        "sender_email": sender_email,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "email_notification_sent": email_notification_sent,
    }
    new_contact_messages = models.ContactMessages(**record_to_be_added)
    db.add(new_contact_messages)
    db.commit()
    db.refresh(new_contact_messages)
    contact_messages_inserted_record = new_contact_messages.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"contact_messages_inserted_record": contact_messages_inserted_record},
    }
    return res


async def put_contact_messages_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutContactMessagesId,
):
    id: str = raw_data.id
    sender_name: str = raw_data.sender_name
    sender_email: str = raw_data.sender_email
    subject: str = raw_data.subject
    message_body: str = raw_data.message_body
    status: str = raw_data.status
    email_notification_sent: Union[int, float] = raw_data.email_notification_sent
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.ContactMessages)
    query = query.filter(and_(models.ContactMessages.id == id))
    contact_messages_edited_record = query.first()

    if contact_messages_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "subject": subject,
            "sender_name": sender_name,
            "message_body": message_body,
            "sender_email": sender_email,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "email_notification_sent": email_notification_sent,
        }.items():
            setattr(contact_messages_edited_record, key, value)

        db.commit()

        db.refresh(contact_messages_edited_record)

        contact_messages_edited_record = (
            contact_messages_edited_record.to_dict()
            if hasattr(contact_messages_edited_record, "to_dict")
            else vars(contact_messages_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"contact_messages_edited_record": contact_messages_edited_record},
    }
    return res


async def delete_contact_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContactMessages)
    query = query.filter(and_(models.ContactMessages.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        contact_messages_deleted = record_to_delete.to_dict()
    else:
        contact_messages_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"contact_messages_deleted": contact_messages_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Y02tvsMUGcS0BuPp54PoM64Xj9woGrGertmdrCDN-yk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def get_email_notification_log(
    request: Request,
    db: Session,
):

    query = db.query(models.EmailNotificationLog)

    email_notification_log_all = query.all()
    email_notification_log_all = (
        [new_data.to_dict() for new_data in email_notification_log_all]
        if email_notification_log_all
        else email_notification_log_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notification_log_all": email_notification_log_all},
    }
    return res


async def get_email_notification_log_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailNotificationLog)
    query = query.filter(and_(models.EmailNotificationLog.id == id))

    email_notification_log_one = query.first()

    email_notification_log_one = (
        (
            email_notification_log_one.to_dict()
            if hasattr(email_notification_log_one, "to_dict")
            else vars(email_notification_log_one)
        )
        if email_notification_log_one
        else email_notification_log_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notification_log_one": email_notification_log_one},
    }
    return res


async def post_email_notification_log(
    request: Request,
    db: Session,
    raw_data: schemas.PostEmailNotificationLog,
):
    contact_message_id: Union[int, float] = raw_data.contact_message_id
    recipient_email: str = raw_data.recipient_email
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    status: str = raw_data.status
    error_message: str = raw_data.error_message

    record_to_be_added = {
        "status": status,
        "sent_at_dt": sent_at_dt,
        "error_message": error_message,
        "recipient_email": recipient_email,
        "contact_message_id": contact_message_id,
    }
    new_email_notification_log = models.EmailNotificationLog(**record_to_be_added)
    db.add(new_email_notification_log)
    db.commit()
    db.refresh(new_email_notification_log)
    email_notification_log_inserted_record = new_email_notification_log.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "email_notification_log_inserted_record": email_notification_log_inserted_record
        },
    }
    return res


async def put_email_notification_log_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEmailNotificationLogId,
):
    id: str = raw_data.id
    contact_message_id: Union[int, float] = raw_data.contact_message_id
    recipient_email: str = raw_data.recipient_email
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    status: str = raw_data.status
    error_message: str = raw_data.error_message

    query = db.query(models.EmailNotificationLog)
    query = query.filter(and_(models.EmailNotificationLog.id == id))
    email_notification_log_edited_record = query.first()

    if email_notification_log_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "sent_at_dt": sent_at_dt,
            "error_message": error_message,
            "recipient_email": recipient_email,
            "contact_message_id": contact_message_id,
        }.items():
            setattr(email_notification_log_edited_record, key, value)

        db.commit()

        db.refresh(email_notification_log_edited_record)

        email_notification_log_edited_record = (
            email_notification_log_edited_record.to_dict()
            if hasattr(email_notification_log_edited_record, "to_dict")
            else vars(email_notification_log_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "email_notification_log_edited_record": email_notification_log_edited_record
        },
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJwcmltb2Nob3dkaHVyeTFAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiZDJlOTNkZTM5ZDAyNDliMDlkM2YyNzhmMDZkNDU4OGMiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExNCIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAicHJpbW9jaG93ZGh1cnkiLCAic2lnbnVwX3F1ZXN0aW9uIjogMCwgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODEzMjc0ODYsICJleHBpcnlfdGltZSI6IDE3ODEzMjc0ODZ9VDVgpq4blIGnixHoWSQ_8VvcwI5tdS5Y-9nNK6RlDEKKCZv06L7m3n9efCbGo0pZfVaLve2lzqGXhGqg7LOoDA",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_4d070cc3bdc941a99df25af0e2cfad11",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_admin_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.AdminSessions)

    admin_sessions_all = query.all()
    admin_sessions_all = (
        [new_data.to_dict() for new_data in admin_sessions_all]
        if admin_sessions_all
        else admin_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_sessions_all": admin_sessions_all},
    }
    return res


async def get_admin_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminSessions)
    query = query.filter(and_(models.AdminSessions.id == id))

    admin_sessions_one = query.first()

    admin_sessions_one = (
        (
            admin_sessions_one.to_dict()
            if hasattr(admin_sessions_one, "to_dict")
            else vars(admin_sessions_one)
        )
        if admin_sessions_one
        else admin_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_sessions_one": admin_sessions_one},
    }
    return res


async def post_admin_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostAdminSessions,
):
    user_id: Union[int, float] = raw_data.user_id
    session_token: str = raw_data.session_token
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "expires_at_dt": expires_at_dt,
        "session_token": session_token,
    }
    new_admin_sessions = models.AdminSessions(**record_to_be_added)
    db.add(new_admin_sessions)
    db.commit()
    db.refresh(new_admin_sessions)
    admin_sessions_inserted_record = new_admin_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_sessions_inserted_record": admin_sessions_inserted_record},
    }
    return res


async def put_admin_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAdminSessionsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    session_token: str = raw_data.session_token
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AdminSessions)
    query = query.filter(and_(models.AdminSessions.id == id))
    admin_sessions_edited_record = query.first()

    if admin_sessions_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "expires_at_dt": expires_at_dt,
            "session_token": session_token,
        }.items():
            setattr(admin_sessions_edited_record, key, value)

        db.commit()

        db.refresh(admin_sessions_edited_record)

        admin_sessions_edited_record = (
            admin_sessions_edited_record.to_dict()
            if hasattr(admin_sessions_edited_record, "to_dict")
            else vars(admin_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_sessions_edited_record": admin_sessions_edited_record},
    }
    return res


async def delete_admin_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminSessions)
    query = query.filter(and_(models.AdminSessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        admin_sessions_deleted = record_to_delete.to_dict()
    else:
        admin_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_sessions_deleted": admin_sessions_deleted},
    }
    return res


async def delete_email_notification_log_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailNotificationLog)
    query = query.filter(and_(models.EmailNotificationLog.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        email_notification_log_deleted = record_to_delete.to_dict()
    else:
        email_notification_log_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_notification_log_deleted": email_notification_log_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """Y02tvsMUGcS0BuPp54PoM64Xj9woGrGertmdrCDN-yk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_owner_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.OwnerProfiles)

    owner_profiles_all = query.all()
    owner_profiles_all = (
        [new_data.to_dict() for new_data in owner_profiles_all]
        if owner_profiles_all
        else owner_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"owner_profiles_all": owner_profiles_all},
    }
    return res


async def get_owner_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.OwnerProfiles)
    query = query.filter(and_(models.OwnerProfiles.id == id))

    owner_profiles_one = query.first()

    owner_profiles_one = (
        (
            owner_profiles_one.to_dict()
            if hasattr(owner_profiles_one, "to_dict")
            else vars(owner_profiles_one)
        )
        if owner_profiles_one
        else owner_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"owner_profiles_one": owner_profiles_one},
    }
    return res


async def post_owner_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostOwnerProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    title: str = raw_data.title
    tagline: str = raw_data.tagline
    bio_html: str = raw_data.bio_html
    avatar_url: str = raw_data.avatar_url
    highlight_stats: str = raw_data.highlight_stats
    booking_embed_code: str = raw_data.booking_embed_code
    notification_email: str = raw_data.notification_email
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "tagline": tagline,
        "user_id": user_id,
        "bio_html": bio_html,
        "full_name": full_name,
        "avatar_url": avatar_url,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "highlight_stats": highlight_stats,
        "booking_embed_code": booking_embed_code,
        "notification_email": notification_email,
    }
    new_owner_profiles = models.OwnerProfiles(**record_to_be_added)
    db.add(new_owner_profiles)
    db.commit()
    db.refresh(new_owner_profiles)
    owner_profiles_inserted_record = new_owner_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"owner_profiles_inserted_record": owner_profiles_inserted_record},
    }
    return res


async def put_owner_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutOwnerProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    title: str = raw_data.title
    tagline: str = raw_data.tagline
    bio_html: str = raw_data.bio_html
    avatar_url: str = raw_data.avatar_url
    highlight_stats: str = raw_data.highlight_stats
    booking_embed_code: str = raw_data.booking_embed_code
    notification_email: str = raw_data.notification_email
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.OwnerProfiles)
    query = query.filter(and_(models.OwnerProfiles.id == id))
    owner_profiles_edited_record = query.first()

    if owner_profiles_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "tagline": tagline,
            "user_id": user_id,
            "bio_html": bio_html,
            "full_name": full_name,
            "avatar_url": avatar_url,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "highlight_stats": highlight_stats,
            "booking_embed_code": booking_embed_code,
            "notification_email": notification_email,
        }.items():
            setattr(owner_profiles_edited_record, key, value)

        db.commit()

        db.refresh(owner_profiles_edited_record)

        owner_profiles_edited_record = (
            owner_profiles_edited_record.to_dict()
            if hasattr(owner_profiles_edited_record, "to_dict")
            else vars(owner_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"owner_profiles_edited_record": owner_profiles_edited_record},
    }
    return res


async def delete_owner_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.OwnerProfiles)
    query = query.filter(and_(models.OwnerProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        owner_profiles_deleted = record_to_delete.to_dict()
    else:
        owner_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"owner_profiles_deleted": owner_profiles_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """Y02tvsMUGcS0BuPp54PoM64Xj9woGrGertmdrCDN-yk=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_social_links(
    request: Request,
    db: Session,
):

    query = db.query(models.SocialLinks)

    social_links_all = query.all()
    social_links_all = (
        [new_data.to_dict() for new_data in social_links_all]
        if social_links_all
        else social_links_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"social_links_all": social_links_all},
    }
    return res


async def get_social_links_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SocialLinks)
    query = query.filter(and_(models.SocialLinks.id == id))

    social_links_one = query.first()

    social_links_one = (
        (
            social_links_one.to_dict()
            if hasattr(social_links_one, "to_dict")
            else vars(social_links_one)
        )
        if social_links_one
        else social_links_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"social_links_one": social_links_one},
    }
    return res


async def post_social_links(
    request: Request,
    db: Session,
    raw_data: schemas.PostSocialLinks,
):
    platform_name: str = raw_data.platform_name
    url: str = raw_data.url
    icon_identifier: str = raw_data.icon_identifier
    display_order: Union[int, float] = raw_data.display_order
    is_active: Union[int, float] = raw_data.is_active

    record_to_be_added = {
        "url": url,
        "is_active": is_active,
        "display_order": display_order,
        "platform_name": platform_name,
        "icon_identifier": icon_identifier,
    }
    new_social_links = models.SocialLinks(**record_to_be_added)
    db.add(new_social_links)
    db.commit()
    db.refresh(new_social_links)
    social_links_inserted_record = new_social_links.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"social_links_inserted_record": social_links_inserted_record},
    }
    return res


async def put_social_links_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSocialLinksId,
):
    id: str = raw_data.id
    platform_name: str = raw_data.platform_name
    url: str = raw_data.url
    icon_identifier: str = raw_data.icon_identifier
    display_order: Union[int, float] = raw_data.display_order
    is_active: Union[int, float] = raw_data.is_active

    query = db.query(models.SocialLinks)
    query = query.filter(and_(models.SocialLinks.id == id))
    social_links_edited_record = query.first()

    if social_links_edited_record:
        for key, value in {
            "id": id,
            "url": url,
            "is_active": is_active,
            "display_order": display_order,
            "platform_name": platform_name,
            "icon_identifier": icon_identifier,
        }.items():
            setattr(social_links_edited_record, key, value)

        db.commit()

        db.refresh(social_links_edited_record)

        social_links_edited_record = (
            social_links_edited_record.to_dict()
            if hasattr(social_links_edited_record, "to_dict")
            else vars(social_links_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"social_links_edited_record": social_links_edited_record},
    }
    return res


async def delete_social_links_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SocialLinks)
    query = query.filter(and_(models.SocialLinks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        social_links_deleted = record_to_delete.to_dict()
    else:
        social_links_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"social_links_deleted": social_links_deleted},
    }
    return res
