"""HTTP commands of the receiver (AD-7)."""

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, StrictFloat, StrictInt, model_validator
from starlette.responses import JSONResponse

from ....core.domain import Mode, ReceiverSettings
from ....core.ports import IqSource, SettingRefused, SourceUnavailable
from ....core.usecases.tune_receiver import (
    FrequencyOutOfRange,
    GainNotSupported,
    ReceiverTuner,
    SampleRateNotSupported,
    StationOutOfRange,
    WrongMode,
)


class _Command(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # An absent field is left alone, but null is not a setting.
    center_frequency_hz: StrictInt = None  # type: ignore[assignment]
    gain_db: StrictFloat = None  # type: ignore[assignment]

    @model_validator(mode="after")
    def _not_empty(self) -> _Command:
        if not self.model_fields_set:
            raise ValueError("a command needs at least one setting")
        return self


class _ModeCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Mode


class _StationCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    frequency_hz: StrictInt


_WRONG_MODE_MESSAGES = {
    Mode.SPECTRUM: "Ouvre l'onglet Radio pour choisir une station.",
    Mode.FM_RADIO: "En mode radio, choisis une station.",
}


def _refusal(code: str, message: str, status_code: int = 422) -> JSONResponse:
    return JSONResponse({"code": code, "message": message}, status_code=status_code)


def _mhz(frequency_hz: int) -> str:
    return f"{frequency_hz / 1e6:.6f}".rstrip("0").rstrip(".")


def add_receiver_commands(app: FastAPI, tuner: ReceiverTuner, source: IqSource) -> None:
    router = APIRouter(prefix="/api")

    # Not a coroutine: applying a setting may take time, and must not delay the display.
    @router.patch("/receiver")
    def tune(command: _Command) -> ReceiverSettings:
        return tuner.tune(command.center_frequency_hz, command.gain_db)

    @router.put("/mode")
    def change_mode(command: _ModeCommand) -> _ModeCommand:
        tuner.change_mode(command.mode)
        return command

    @router.put("/radio/station")
    def choose_station(command: _StationCommand) -> _StationCommand:
        tuner.choose_station(command.frequency_hz)
        return command

    @app.exception_handler(WrongMode)
    async def wrong_mode(_request: Request, error: WrongMode) -> JSONResponse:
        return _refusal("wrong_mode", _WRONG_MODE_MESSAGES[error.active], 409)

    @app.exception_handler(SampleRateNotSupported)
    async def sample_rate_not_supported(_request: Request, _error: Exception) -> JSONResponse:
        return _refusal(
            "sample_rate_not_supported",
            "La radio FM demande un débit multiple de 240 000 échantillons par seconde, "
            "au moins 1 200 000.",
            409,
        )

    @app.exception_handler(StationOutOfRange)
    async def station_out_of_range(_request: Request, _error: Exception) -> JSONResponse:
        return _refusal("frequency_out_of_range", "Une station FM va de 87,5 à 108 MHz.")

    @app.exception_handler(FrequencyOutOfRange)
    async def out_of_range(_request: Request, _error: Exception) -> JSONResponse:
        limits = source.limits
        low, high = _mhz(limits.min_center_frequency_hz), _mhz(limits.max_center_frequency_hz)
        return _refusal(
            "frequency_out_of_range", f"Hors limites : la SDR couvre {low} à {high} MHz."
        )

    @app.exception_handler(GainNotSupported)
    async def gain_not_supported(_request: Request, _error: Exception) -> JSONResponse:
        return _refusal("gain_not_supported", "La SDR n'accepte pas ce gain.")

    @app.exception_handler(SettingRefused)
    async def setting_refused(_request: Request, refusal: Exception) -> JSONResponse:
        return _refusal("setting_refused", str(refusal))

    @app.exception_handler(SourceUnavailable)
    async def source_unavailable(_request: Request, _error: Exception) -> JSONResponse:
        return _refusal("source_unavailable", "La SDR n'est pas disponible.", 503)

    @app.exception_handler(RequestValidationError)
    async def invalid_command(_request: Request, _error: Exception) -> JSONResponse:
        return _refusal("invalid_command", "Commande invalide.")

    app.include_router(router)
