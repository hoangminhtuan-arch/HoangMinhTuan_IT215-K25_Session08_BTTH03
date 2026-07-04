from fastapi import FastAPI, status, Request, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from fastapi.responses import JSONResponse
from enum import Enum

app = FastAPI()

desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]
bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]

class BaseResponse(BaseModel):
    status_code: int
    message: Optional[str]
    data: Optional[Any]
    error: Optional[Any]
    timestamp: str
    path: str

def create_response(status_code, message, data, error, timestamp, path):
    return BaseResponse(
        status_code = status_code,
        message = message,
        data = data,
        error = error,
        timestamp = timestamp,
        path = path
    )

def get_data_index(data_in, desk_id):
    for i, v in enumerate(data_in):
        if v["id"] == desk_id:
            return i
    return -1

class StatusAvaiable(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"

class CreateDesk(BaseModel):
    id: int
    desk_number: str
    zone: str
    price_per_day: float = Field(gt=0)
    status: StatusAvaiable

class UpdateDesk(BaseModel):
    desk_number: Optional[str] = None
    zone: Optional[str] = None
    price_per_day: Optional[float] = Field(None, gt=0)
    status: Optional[StatusAvaiable] = None

class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"

class CreateBooking(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: str
    payment_status: PaymentStatus


@app.post("/desks")
def create_desk(new_desk: CreateDesk, request: Request):
    if get_data_index(desks, new_desk.id) >= 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Id đã tồn tại")
    
    for desk in desks:
        if desk["desk_number"] == new_desk.desk_number:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="desk_number không được trùng lặp")

    desks.append(new_desk.model_dump())
    return create_response(
        status.HTTP_201_CREATED,
        "Đã thêm thành công",
        new_desk.model_dump(),
        None,
        datetime.now().isoformat(),
        request.url.path
    )

@app.get("/desks")
def get_all_desks(
    request: Request, 
    zone_keyword: Optional[str] = None, 
    max_price: Optional[float] = None, 
    status_filter: Optional[StatusAvaiable] = None
):
    filtered_desks = desks.copy()
    
    if zone_keyword:
        filtered_desks = [d for d in filtered_desks if zone_keyword.lower() in d["zone"].lower()]
    
    if max_price is not None:
        filtered_desks = [d for d in filtered_desks if d["price_per_day"] <= max_price]
        
    if status_filter:
        filtered_desks = [d for d in filtered_desks if d["status"] == status_filter.value]

    return create_response(
        status.HTTP_200_OK,
        "Hiển thị thành công",
        filtered_desks,
        None,
        datetime.now().isoformat(),
        request.url.path
    )

@app.get("/desks/{desk_id}")
def get_desk_by_id(desk_id: int, request: Request):
    data_index = get_data_index(desks, desk_id)
    if data_index == -1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    return create_response(
        status.HTTP_200_OK,
        "Hiển thị thành công",
        desks[data_index],
        None,
        datetime.now().isoformat(),
        request.url.path
    )

@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, new_data: UpdateDesk, request: Request):
    data_index = get_data_index(desks, desk_id)
    if data_index == -1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    
    current_desk_data = desks[data_index]
    updated_fields = new_data.model_dump(exclude_unset=True)
    
    if "desk_number" in updated_fields:
        for desk in desks:
            if desk["desk_number"] == updated_fields["desk_number"] and desk["id"] != desk_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="desk_number không được trùng lặp")

    current_desk_data.update(updated_fields)
    return create_response(
        status.HTTP_200_OK,
        "Cập nhật thành công",
        current_desk_data,
        None,
        datetime.now().isoformat(),
        request.url.path
    )

@app.delete("/desks/{desk_id}")
def delete_desk(desk_id: int, request: Request):
    data_index = get_data_index(desks, desk_id)
    if data_index == -1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    desks.pop(data_index)
    return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)


@app.post("/bookings")
def create_booking(new_booking: CreateBooking, request: Request):
    desk_index = get_data_index(desks, new_booking.desk_id)
    if desk_index == -1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bàn làm việc không tồn tại")
        
    if desks[desk_index]["status"] != "AVAILABLE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bàn làm việc không sẵn sàng cho thuê")
        
    for b in bookings:
        if b["desk_id"] == new_booking.desk_id and b["booking_date"] == new_booking.booking_date:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Vị trí này đã có người đặt trong ngày")
            
    new_id = max([b["id"] for b in bookings]) + 1 if bookings else 1
    
    booking_dict = new_booking.model_dump()
    booking_dict["id"] = new_id
    bookings.append(booking_dict)
    
    return create_response(
        status.HTTP_201_CREATED,
        "Đăng ký đặt chỗ thành công",
        booking_dict,
        None,
        datetime.now().isoformat(),
        request.url.path
    )

@app.get("/bookings")
def get_all_bookings(request: Request):
    return create_response(
        status.HTTP_200_OK,
        "Hiển thị danh sách đặt chỗ thành công",
        bookings,
        None,
        datetime.now().isoformat(),
        request.url.path
    )


@app.exception_handler(HTTPException)
def exception_HTTP_handler(request: Request, exc: HTTPException):
    response = create_response(
        exc.status_code,
        "Failed",
        None,
        exc.detail,
        datetime.now().isoformat(),
        request.url.path
    )
    return JSONResponse(status_code=response.status_code, content=response.model_dump())

@app.exception_handler(Exception)
def exception_general_handler(request: Request, exc: Exception):
    response = create_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        None,
        None,
        str(exc),
        datetime.now().isoformat(),
        request.url.path
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response.model_dump()
    )