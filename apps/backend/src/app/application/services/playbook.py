from uuid import UUID

from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.playbook import (
    CreatePlaybookDto,
    PlaybookDto,
    UpdatePlaybookDto,
)
from app.domain.entities.playbook import Playbook
from app.domain.exception import ForbiddenException, NotFoundException
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork
from app.domain.repositories.user_repository import UserRepository


class PlaybookService:
    def __init__(
            self,
            user_repo: UserRepository,
            playbook_repo: Repository[Playbook],
            uow: UnitOfWork,
    ) -> None:
        self._user_repo = user_repo
        self._playbook_repo = playbook_repo
        self._uow = uow

    def _get_user_playbook(self, playbook_id: UUID, user_id: UUID) -> Playbook:
        playbook = self._playbook_repo.get(playbook_id)
        if playbook is None:
            raise NotFoundException("PLAYBOOK_NOT_FOUND", "le playbook est introuvable")
        if playbook.user_id != user_id:
            raise ForbiddenException("PLAYBOOK_USER_FORBIDDEN")
        return playbook

    def create_playbook(self, create_playbook: CreatePlaybookDto) -> Result[CreatedDto]:
        try:
            user = self._user_repo.get(create_playbook.user_id)
            if user is None:
                raise NotFoundException("USER_NOT_FOUND", "l'utilisateur est introuvable")

            playbook = Playbook(
                user_id=create_playbook.user_id,
                name=create_playbook.name,
                description=create_playbook.description,
                instruction_md=create_playbook.instruction_md,
            )
            self._playbook_repo.create(playbook)
            self._uow.commit()
            return Result.success(CreatedDto(str(playbook.id)))
        except Exception as e:
            return Result.fail(e)

    def update_playbook(self, update: UpdatePlaybookDto) -> Result[None]:
        try:
            playbook = self._get_user_playbook(update.playbook_id, update.user_id)

            if update.name is not None:
                playbook.set_name(update.name)
            if update.description is not None:
                playbook.set_description(update.description)
            if update.instruction_md is not None:
                playbook.set_instruction_md(update.instruction_md)

            if playbook.has_changed:
                self._playbook_repo.update(playbook)
                self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def get_playbook(self, playbook_id: UUID, user_id: UUID) -> Result[PlaybookDto]:
        try:
            playbook = self._get_user_playbook(playbook_id, user_id)
            return Result.success(PlaybookDto.from_model(playbook))
        except Exception as e:
            return Result.fail(e)

    def get_all_playbook(self, user_id: UUID) -> Result[ListDto[PlaybookDto]]:
        try:
            user = self._user_repo.get(user_id)
            if user is None:
                raise NotFoundException("USER_NOT_FOUND", "l'utilisateur est introuvable")

            query = Query(
                conditions=(
                    Condition(field="user_id", operator=Comparator.EQUAL, value=user_id),
                )
            )
            playbooks = self._playbook_repo.get_all(query)
            return Result.success(
                ListDto(
                    items=[PlaybookDto.from_model(p) for p in playbooks.items],
                    total=playbooks.total,
                )
            )
        except Exception as e:
            return Result.fail(e)

    def delete_playbook(self, playbook_id: UUID, user_id: UUID) -> Result[None]:
        try:
            playbook = self._get_user_playbook(playbook_id, user_id)
            self._playbook_repo.delete(str(playbook.id))
            self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)
