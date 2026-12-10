from app.models import (
    User,
    Dataset,
    IndustryGroup,
    SubSector,
    Organization
)
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User, Dataset



def create_user(
    db: Session,
    email: str,
    hashed_password: str
) -> User:
    user = User(
        user_email=email,
        user_password=hashed_password
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User).where(User.user_email == email)
    )


def get_user_by_id(db: Session, user_id: UUID) -> User | None:
    return db.get(User, user_id)



def create_dataset(db: Session, dataset_data: dict) -> Dataset:
    dataset = Dataset(**dataset_data)

    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    return dataset


def get_dataset(
    db: Session,
    dataset_id: UUID,
    user_id: UUID
) -> Dataset | None:
    return db.scalar(
        select(Dataset).where(
            Dataset.dataset_id == dataset_id,
            Dataset.user_id == user_id
        )
    )


def get_user_datasets(db: Session, user_id: UUID) -> list[Dataset]:
    return list(
        db.scalars(
            select(Dataset)
            .where(Dataset.user_id == user_id)
            .order_by(Dataset.created_at.desc())
        ).all()
    )


def update_dataset_status(
    db: Session,
    dataset_id: UUID,
    upload_status: str | None = None,
    processing_status: str | None = None,
    error_message: str | None = None
) -> Dataset | None:

    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        return None

    if upload_status is not None:
        dataset.upload_status = upload_status

    if processing_status is not None:
        dataset.processing_status = processing_status

    if error_message is not None:
        dataset.error_message = error_message

    db.commit()
    db.refresh(dataset)

    return dataset


def delete_dataset(db: Session, dataset_id: UUID) -> bool:
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        return False

    db.delete(dataset)
    db.commit()

    return True


# -------------------------
# INDUSTRY GROUP OPERATIONS
# -------------------------

def create_industry_group(db: Session, data: dict) -> IndustryGroup:
    group = IndustryGroup(**data)

    db.add(group)
    db.commit()
    db.refresh(group)

    return group


def get_industry_group(db: Session, group_id: UUID) -> IndustryGroup | None:
    return db.get(IndustryGroup, group_id)


def get_industry_groups(db: Session) -> list[IndustryGroup]:
    return list(db.scalars(select(IndustryGroup)).all())


# -------------------------
# SUB-SECTOR OPERATIONS
# -------------------------

def create_sub_sector(db: Session, data: dict) -> SubSector:
    sub_sector = SubSector(**data)

    db.add(sub_sector)
    db.commit()
    db.refresh(sub_sector)

    return sub_sector


def get_sub_sector(db: Session, sub_sector_id: UUID) -> SubSector | None:
    return db.get(SubSector, sub_sector_id)


def get_industry_sub_sectors(
    db: Session,
    group_id: UUID
) -> list[SubSector]:
    return list(
        db.scalars(
            select(SubSector).where(
                SubSector.industry_group_id == group_id
            )
        ).all()
    )


# -------------------------
# ORGANIZATION OPERATIONS
# -------------------------

def create_organization(db: Session, data: dict) -> Organization:
    organization = Organization(**data)

    db.add(organization)
    db.commit()
    db.refresh(organization)

    return organization


def get_organization(
    db: Session,
    organization_id: UUID
) -> Organization | None:
    return db.get(Organization, organization_id)


def get_organizations(db: Session) -> list[Organization]:
    return list(db.scalars(select(Organization)).all())
