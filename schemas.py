from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AdminSessions(BaseModel):
    user_id: int
    session_token: str
    expires_at_dt: Any
    created_at_dt: Optional[Any]=None


class ReadAdminSessions(BaseModel):
    user_id: int
    session_token: str
    expires_at_dt: Any
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ContactMessages(BaseModel):
    sender_name: str
    sender_email: str
    subject: str
    message_body: str
    status: str
    email_notification_sent: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadContactMessages(BaseModel):
    sender_name: str
    sender_email: str
    subject: str
    message_body: str
    status: str
    email_notification_sent: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EmailNotificationLog(BaseModel):
    contact_message_id: int
    recipient_email: str
    sent_at_dt: Optional[Any]=None
    status: str
    error_message: Optional[str]=None


class ReadEmailNotificationLog(BaseModel):
    contact_message_id: int
    recipient_email: str
    sent_at_dt: Optional[Any]=None
    status: str
    error_message: Optional[str]=None
    class Config:
        from_attributes = True


class OwnerProfiles(BaseModel):
    user_id: int
    full_name: str
    title: Optional[str]=None
    tagline: Optional[str]=None
    bio_html: Optional[str]=None
    avatar_url: Optional[str]=None
    highlight_stats: Optional[str]=None
    booking_embed_code: Optional[str]=None
    notification_email: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadOwnerProfiles(BaseModel):
    user_id: int
    full_name: str
    title: Optional[str]=None
    tagline: Optional[str]=None
    bio_html: Optional[str]=None
    avatar_url: Optional[str]=None
    highlight_stats: Optional[str]=None
    booking_embed_code: Optional[str]=None
    notification_email: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SocialLinks(BaseModel):
    platform_name: str
    url: str
    icon_identifier: Optional[str]=None
    display_order: int
    is_active: int


class ReadSocialLinks(BaseModel):
    platform_name: str
    url: str
    icon_identifier: Optional[str]=None
    display_order: int
    is_active: int
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostContactMessages(BaseModel):
    sender_name: str = Field(..., max_length=150)
    sender_email: str = Field(..., max_length=255)
    subject: str = Field(..., max_length=255)
    message_body: str = Field(..., max_length=100)
    status: str = Field(..., max_length=20)
    email_notification_sent: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutContactMessagesId(BaseModel):
    id: str = Field(..., max_length=100)
    sender_name: str = Field(..., max_length=150)
    sender_email: str = Field(..., max_length=255)
    subject: str = Field(..., max_length=255)
    message_body: str = Field(..., max_length=100)
    status: str = Field(..., max_length=20)
    email_notification_sent: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostEmailNotificationLog(BaseModel):
    contact_message_id: int = Field(...)
    recipient_email: str = Field(..., max_length=255)
    sent_at_dt: Optional[str]=None
    status: str = Field(..., max_length=20)
    error_message: Optional[str]=None

    class Config:
        from_attributes = True



class PutEmailNotificationLogId(BaseModel):
    id: str = Field(..., max_length=100)
    contact_message_id: int = Field(...)
    recipient_email: str = Field(..., max_length=255)
    sent_at_dt: Optional[str]=None
    status: str = Field(..., max_length=20)
    error_message: Optional[str]=None

    class Config:
        from_attributes = True



class PostAdminSessions(BaseModel):
    user_id: int = Field(...)
    session_token: str = Field(..., max_length=512)
    expires_at_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAdminSessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    session_token: str = Field(..., max_length=512)
    expires_at_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostOwnerProfiles(BaseModel):
    user_id: int = Field(...)
    full_name: str = Field(..., max_length=150)
    title: Optional[str]=None
    tagline: Optional[str]=None
    bio_html: Optional[str]=None
    avatar_url: Optional[str]=None
    highlight_stats: Optional[str]=None
    booking_embed_code: Optional[str]=None
    notification_email: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutOwnerProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    full_name: str = Field(..., max_length=150)
    title: Optional[str]=None
    tagline: Optional[str]=None
    bio_html: Optional[str]=None
    avatar_url: Optional[str]=None
    highlight_stats: Optional[str]=None
    booking_embed_code: Optional[str]=None
    notification_email: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSocialLinks(BaseModel):
    platform_name: str = Field(..., max_length=100)
    url: str = Field(..., max_length=100)
    icon_identifier: Optional[str]=None
    display_order: int = Field(...)
    is_active: int = Field(...)

    class Config:
        from_attributes = True



class PutSocialLinksId(BaseModel):
    id: str = Field(..., max_length=100)
    platform_name: str = Field(..., max_length=100)
    url: str = Field(..., max_length=100)
    icon_identifier: Optional[str]=None
    display_order: int = Field(...)
    is_active: int = Field(...)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetContactMessagesIdQueryParams(BaseModel):
    """Query parameter validation for get_contact_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteContactMessagesIdQueryParams(BaseModel):
    """Query parameter validation for delete_contact_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEmailNotificationLogIdQueryParams(BaseModel):
    """Query parameter validation for get_email_notification_log_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAdminSessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_admin_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAdminSessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_admin_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEmailNotificationLogIdQueryParams(BaseModel):
    """Query parameter validation for delete_email_notification_log_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetOwnerProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_owner_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteOwnerProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_owner_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSocialLinksIdQueryParams(BaseModel):
    """Query parameter validation for get_social_links_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSocialLinksIdQueryParams(BaseModel):
    """Query parameter validation for delete_social_links_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
