from fastapi import FastAPI, HTTPException,Request
from aegis.core.context import SecurityContext, Role, set_security_context
from aegis.core.schemas import AegisResponse, SensitivityTier
from aegis.guardrails.shield import EdgeShield
from aegis.router.router import DataSovereigntyRouter
from aegis.agents.maker_checker import MakerCheckerEngine
from aegis.governance.worm_ledger import WORMAuditLedger

app = FastAPI(title = "Project Aefis Api GATEWAY",version = "1.0.0")
@app.post("/v1/chat")
async def process_chat(request:Request):
    """
    The main API entrypoint for Aegis. Simulates an incoming JSON request.
    Expected JSON body: {"query": "...", "user_id": "...", "role": "..."}
    """
    try:
        body = await request.json()
        raw_query = body.get("query","")
        user_id = body.get("user_id", "anonymous")
        role_str = body.get("role", "customer")


        ctx = SecurityContext(
                user_id=user_id,
                role=Role(role_str),
                is_corporate_network=True  # Simulated for this API endpoint
            )
        set_security_context(ctx)

        try:
                aegis_req = EdgeShield.process_incoming_request(raw_query)
        except ValueError as e:
                # If Prompt Injection detected, abort immediately!
                raise HTTPException(status_code=403, detail=str(e))

        if "TOK_ACC_" in aegis_req.sanitized_query:
                aegis_req.sensitivity_tier = SensitivityTier.RESTRICTED_PII

        # 3. Module 2: Data-Sovereignty Router
        routing_decision = DataSovereigntyRouter.route_request(aegis_req)

        if aegis_req.sensitivity_tier == SensitivityTier.RESTRICTED_PII:
                mock_action = f"Retrieve portfolio details for {aegis_req.sanitized_query}"
                final_response = MakerCheckerEngine.execute_maker_checker_workflow(aegis_req, mock_action)
        else:
            # Standard query response
            final_response = AegisResponse(
                trace_id=str(ctx.trace_id),
                answer=f"Simulated LLM Answer from {routing_decision['model_name']}: Processed clean query -> {aegis_req.sanitized_query}",
                routed_model=routing_decision['model_name'],
                sensitivity_tier=aegis_req.sensitivity_tier
            )

        audit_hash = WORMAuditLedger.record_transaction(final_response)
        final_response.audit_hash = audit_hash


        return final_response.model_dump()

    except HTTPException :
          raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")





