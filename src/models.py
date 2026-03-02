from __future__ import annotations

from pydantic import BaseModel, Field


class GeneralInfo(BaseModel):
    customer: str | None = None
    load_id: str | None = None
    revenue: float | None = None
    distance: float | None = None
    tailer_type: str | None = None
    tailer_length: float | None = None
    customer_contact: str | None = None
    customer_phone: str | None = None
    customer_email: str | None = None
    carrier_contact: str | None = None
    carrier_phone: str | None = None
    carrier_email: str | None = None


class CommodityItem(BaseModel):
    commodity: str | None = None
    quantity: float | None = None
    package_type: str | None = None
    weight: float | None = None


class RouteStop(BaseModel):
    stop_type: str | None = None
    full_address: str | None = None
    date_time: str | None = None
    business_name: str | None = None
    operation_at_stop: str | None = None
    commodity: str | None = None
    quantity: float | None = None
    package_type: str | None = None
    special_instructions: str | None = None


class WaybillData(BaseModel):
    general_info: GeneralInfo = Field(default_factory=GeneralInfo)
    commodities: list[CommodityItem] = Field(default_factory=list)
    route_stops: list[RouteStop] = Field(default_factory=list)
