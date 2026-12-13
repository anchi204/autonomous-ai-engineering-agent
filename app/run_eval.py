from app.evaluation import run
import json
if __name__=="__main__":
    results=run()
    print(json.dumps({"passed":sum(x["passed"] for x in results),"total":len(results),"results":results},indent=2))
    raise SystemExit(0 if all(x["passed"] for x in results) else 1)
