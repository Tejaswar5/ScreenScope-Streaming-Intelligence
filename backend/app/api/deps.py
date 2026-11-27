from fastapi import Request, HTTPException

def get_runtime(request: Request):
    runtime = getattr(request.app.state, "runtime", None)
    if runtime is None:
        raise HTTPException(status_code=503, detail="Netflix catalog could not be loaded. Check the dataset path.")
    return runtime
