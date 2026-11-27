from fastapi import FastAPI, File, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.parse_verifier import ParseVerificationError
from app.models.schemas import (
    ErrorCode,
    ErrorResponse,
    ScanResponse,
    SolveRequest,
    SolveResponse,
)
from app.services.linear import ParsedLinear, solve_linear
from app.services.parser import ParseError, parse_problem
from app.services.polynomial import ParsedPolynomial, solve_polynomial
from app.services.quadratic import SolverError, solve
from app.services.scanner import ScanError, scan_math_image
from app.services.system_linear import ParsedSystemLinear, solve_system_linear
from app.solvers.wave2_router import try_solve_wave2
from app.solvers.wave3_router import try_solve_wave3

app = FastAPI(title="Khmer Math Solver API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ParseVerificationError)
async def parse_verification_exception_handler(
    _: Request, exc: ParseVerificationError
) -> JSONResponse:
    content = {
        "error_code": ErrorCode.INVALID_LATEX.value,
        **exc.to_payload(),
    }
    return JSONResponse(status_code=422, content=content)


@app.exception_handler(ParseError)
@app.exception_handler(SolverError)
@app.exception_handler(ScanError)
async def solver_exception_handler(
    _: Request, exc: ParseError | SolverError | ScanError
) -> JSONResponse:
    payload = ErrorResponse(error_code=exc.code, message_km=exc.message)
    return JSONResponse(status_code=422, content=payload.model_dump())


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/solve",
    response_model=SolveResponse,
    responses={422: {"model": ErrorResponse}},
)
async def solve_endpoint(req: SolveRequest) -> SolveResponse | dict | JSONResponse:
    try:
        wave3_result = try_solve_wave3(req.latex)
        if wave3_result is not None:
            return wave3_result
        wave2_result = try_solve_wave2(req.latex)
    except ParseVerificationError:
        raise
    except ValueError:
        payload = ErrorResponse(
            error_code=ErrorCode.INVALID_LATEX,
            message_km="ទម្រង់លំហាត់មិនត្រឹមត្រូវ សូមពិនិត្យមើលម្តងទៀត។",
        )
        return JSONResponse(status_code=422, content=payload.model_dump())

    if wave2_result is not None:
        return wave2_result

    parsed = parse_problem(req.latex)
    if isinstance(parsed, ParsedLinear):
        return solve_linear(parsed)
    if isinstance(parsed, ParsedSystemLinear):
        return solve_system_linear(parsed)
    if isinstance(parsed, ParsedPolynomial):
        return solve_polynomial(parsed)
    return solve(parsed)


@app.post(
    "/api/scan",
    response_model=ScanResponse,
    responses={422: {"model": ErrorResponse}},
)
async def scan_endpoint(file: UploadFile = File(...)) -> ScanResponse:
    image_bytes = await file.read()
    mime_type = file.content_type or "image/jpeg"
    result = scan_math_image(image_bytes=image_bytes, mime_type=mime_type)
    return ScanResponse(**result)