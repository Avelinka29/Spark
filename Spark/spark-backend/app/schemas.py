import uuid
import base64
import binascii
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from urllib.parse import urlsplit


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=120)
    username: str | None = Field(default=None, pattern=r"^[a-z0-9_]{3,32}$")
    organization_name: str | None = Field(default=None, min_length=2, max_length=160)


class UsernameUpdate(BaseModel):
    username: str = Field(pattern=r"^[a-z0-9_]{3,32}$")


class EmailRequest(BaseModel):
    email: EmailStr


class VerifyCodeRequest(EmailRequest):
    code: str = Field(pattern=r"^\d{6}$")


class ResetPasswordRequest(VerifyCodeRequest):
    new_password: str = Field(min_length=8, max_length=128)


class MessageResponse(BaseModel):
    message: str
    development_code: str | None = None


class AvatarRequest(BaseModel):
    data: str = Field(min_length=4)
    content_type: Literal["image/jpeg", "image/png"]

    def decoded_data(self) -> bytes:
        try:
            return base64.b64decode(self.data, validate=True)
        except (ValueError, binascii.Error) as error:
            raise ValueError("Invalid avatar data") from error


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=320)
    password: str


class GoogleAuthRequest(BaseModel):
    id_token: str = Field(min_length=20)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class OpportunityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: str
    title: str
    summary: str
    details: str
    organizer: str
    source_url: str | None = None
    registration_url: str | None = None
    accepts_registrations: bool = False
    owner_id: uuid.UUID | None = None
    image_url: str | None
    location_name: str
    latitude: float | None
    longitude: float | None
    starts_at: date | None
    ends_at: date | None
    deadline: date | None
    reward: int | None


class FollowCreate(BaseModel):
    kind: Literal["topic", "organizer", "organization", "project"]
    value: str = Field(min_length=1, max_length=160)


class FollowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    kind: Literal["topic", "organizer", "organization", "project"]
    value: str
    label: str


class RecommendationFeedbackRequest(BaseModel):
    helpful: bool


class ReportCreate(BaseModel):
    kind: Literal["user", "project", "opportunity"]
    target_id: uuid.UUID
    reason: str = Field(min_length=5, max_length=1000)


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    kind: str
    target_id: uuid.UUID
    reason: str
    status: str
    created_at: datetime


class ReportDecision(BaseModel):
    status: Literal["reviewed", "dismissed"]


class OpportunityCreate(BaseModel):
    category: str = Field(min_length=2, max_length=50)
    title: str = Field(min_length=3, max_length=200)
    summary: str = Field(min_length=3, max_length=1000)
    details: str = Field(min_length=3, max_length=5000)
    image_url: str | None = None
    source_url: str | None = Field(default=None, max_length=2048)
    registration_url: str | None = Field(default=None, max_length=2048)
    accepts_registrations: bool = False
    location_name: str = Field(min_length=2, max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    starts_at: date | None = None
    ends_at: date | None = None
    deadline: date | None = None
    reward: int | None = Field(default=None, ge=0)

    @field_validator("source_url", "registration_url")
    @classmethod
    def source_must_be_https(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Source must be an HTTPS link")
        return value


class EventRegistrationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    message: str = Field(default="", max_length=1000)


class EventRegistrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    email: EmailStr
    message: str
    created_at: datetime


class OrganizationSummary(BaseModel):
    id: uuid.UUID
    name: str
    region: str
    bio: str


class OrganizationDetail(OrganizationSummary):
    events: list[OpportunityResponse]


class EventProposalCreate(BaseModel):
    event: OpportunityCreate
    message: str = Field(min_length=3, max_length=2000)


class EventProposalResponse(BaseModel):
    id: uuid.UUID
    author_id: uuid.UUID
    author_name: str
    event: OpportunityCreate
    message: str
    status: str
    created_at: datetime


class EventProposalDecision(BaseModel):
    status: Literal["approved", "rejected"]


class RoleCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    skills: str = ""


class RoleResponse(RoleCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_open: bool


class RoleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=120)
    skills: str | None = None
    is_open: bool | None = None


class ProjectCreate(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=2, max_length=200)
    summary: str = Field(min_length=10)
    owner_role: str = Field(min_length=2, max_length=120)
    roles: list[RoleCreate] = []


class ProjectUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=2, max_length=80)
    title: str | None = Field(default=None, min_length=2, max_length=200)
    summary: str | None = Field(default=None, min_length=10)
    owner_role: str | None = Field(default=None, min_length=2, max_length=120)
    result_url: str | None = Field(default=None, max_length=2048)

    @field_validator("result_url")
    @classmethod
    def result_must_be_https(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return value
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Result must be an HTTPS link")
        return value


class ProjectResponse(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    result_url: str | None = None
    roles: list[RoleResponse]


class FollowFeed(BaseModel):
    opportunities: list[OpportunityResponse]
    projects: list[ProjectResponse]


class ApplicationStatusUpdate(BaseModel):
    status: Literal["accepted", "rejected"]


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    user_name: str
    role_id: uuid.UUID
    role_title: str
    project_id: uuid.UUID
    project_title: str
    status: str


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    name: str
    birth_date: date | None = None
    username: str | None = None
    region: str
    bio: str
    skills: list[str]
    interests: list[str]
    account_type: str = "user"
    organization_name: str | None = None
    organization_status: str | None = None
    portfolio_public: bool = True


class PersonalGoalUpdate(BaseModel):
    goal: str = Field(max_length=200)


class PortfolioVisibilityUpdate(BaseModel):
    portfolio_public: bool


class ProfileUpdate(BaseModel):
    birth_date: date | None = None
    name: str | None = Field(default=None, min_length=2, max_length=120)
    region: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    skills: list[str] | None = Field(default=None, max_length=30)
    interests: list[str] | None = Field(default=None, max_length=30)

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date | None) -> date | None:
        if value is not None and (value > date.today() or value.year < 1900):
            raise ValueError("Invalid birth date")
        return value


class OrganizationProfileUpdate(BaseModel):
    organization_name: str = Field(min_length=2, max_length=160)


class OrganizationApplicationResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: EmailStr
    organization_name: str
    organization_status: str


class OrganizationDecision(BaseModel):
    status: Literal["approved", "rejected"]


class AttendingFriend(BaseModel):
    id: uuid.UUID
    name: str


class AttendanceResponse(BaseModel):
    going: bool
    attended: bool = False
    verified: bool = False
    friends: list[AttendingFriend]


class AttendanceParticipant(BaseModel):
    id: uuid.UUID
    name: str
    verified: bool


class TeamTaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)


class TeamTaskUpdate(BaseModel):
    done: bool


class TeamTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    done: bool


class TeamWorkspaceData(BaseModel):
    links: str = Field(default="", max_length=4000)
    meeting: str = Field(default="", max_length=300)


class PortfolioProject(BaseModel):
    id: uuid.UUID
    title: str
    role: str
    role_id: uuid.UUID | None = None
    result_url: str | None = None


class PortfolioEvent(BaseModel):
    id: uuid.UUID
    title: str
    verified: bool = False
    starts_at: date | None


class PublicProfileResponse(BaseModel):
    id: uuid.UUID
    name: str
    username: str | None = None
    region: str
    bio: str
    skills: list[str]
    interests: list[str]
    friendship_status: Literal["none", "pending_sent", "pending_received", "friends", "self"]
    portfolio_visible: bool = True
    projects: list[PortfolioProject] = []
    events: list[PortfolioEvent] = []


class FriendResponse(BaseModel):
    friendship_id: uuid.UUID
    user_id: uuid.UUID
    name: str
    region: str
    status: Literal["pending_sent", "pending_received", "friends"]


class ChatResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    project_title: str
    member_count: int
    last_message: str | None = None
    last_message_at: datetime | None = None


class ChatMessageCreate(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    chat_id: uuid.UUID
    sender_id: uuid.UUID
    sender_name: str
    text: str
    created_at: datetime


class AchievementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    issuer: str = Field(min_length=2, max_length=160)
    issued_at: date


class AchievementResponse(AchievementCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    message: str
    is_read: bool
    created_at: datetime
