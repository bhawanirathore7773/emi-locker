"""Local support-only service launcher; never binds publicly."""
import os
import uvicorn
from .config import validate
from .service import create_app,add_fixture_member

def main():
    path=validate(os.environ)
    app=create_app(path)
    if os.environ.get('SUPPORT_SEED_FIXTURES')=='yes':
        for org in ('LAB-A','LAB-B'):
            for role in ('admin','agent','viewer'):
                print(f'{org} {role} local bearer token: {add_fixture_member(path,org,role)}',flush=True)
    uvicorn.run(app,host='127.0.0.1',port=8001,access_log=False)
if __name__=='__main__': main()
