from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class GeneralInfo(BaseModel):
    customer: str
    load_id: str
    revenue: float
    distance: float
    tailer_type: str
    tailer_length: float
    customer_contact: str
    customer_phone: str
    customer_email: str
    carrier_contact: str
    carrier_phone: str
    carrier_email: str


class CommodityItem(BaseModel):
    commodity: str
    quantity: float
    package_type: str
    weight: float


class RouteStop(BaseModel):
    stop_type: str
    full_address: str
    date_time: datetime
    business_name: str
    operation_at_stop: str
    commodity: str
    quantity: float
    package_type: str
    special_instructions: str


class WaybillData(BaseModel):
    general_info: GeneralInfo
    commodities: list[CommodityItem]
    route_stops: list[RouteStop]
