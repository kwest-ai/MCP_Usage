from fastapi import APIRouter, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.session import SessionLocal
from app.db import models
from typing import List, Dict, Any

router = APIRouter(tags=["steps"])

@router.post("/tests/{test_id}/steps")
def add_steps(test_id: str, steps: List[Dict[str, Any]] = Body(...)):
    """Add steps to a test"""
    with SessionLocal() as db:
        # Verify test exists
        test = db.get(models.Test, test_id)
        if not test:
            raise HTTPException(404, "Test not found")
            
        step_objects = []
        for step_data in steps:
            step = models.Step(
                test_id=test_id,
                ordinal=step_data["ordinal"],
                kind=step_data["kind"],
                spec_yaml=step_data.get("spec_yaml"),
                spec_json=step_data.get("spec_json")
            )
            db.add(step)
            step_objects.append(step)
            
        db.commit()
        
        # Refresh to get IDs
        for step in step_objects:
            db.refresh(step)
            
        return {
            "ok": True, 
            "count": len(step_objects),
            "steps": [
                {
                    "id": step.id,
                    "ordinal": step.ordinal,
                    "kind": step.kind
                }
                for step in step_objects
            ]
        }

@router.get("/tests/{test_id}/steps")
def get_steps(test_id: str):
    """Get all steps for a test, ordered by ordinal"""
    with SessionLocal() as db:
        steps = db.scalars(
            select(models.Step)
            .where(models.Step.test_id == test_id)
            .order_by(models.Step.ordinal)
        ).all()
        
        return [
            {
                "id": step.id,
                "test_id": step.test_id,
                "ordinal": step.ordinal,
                "kind": step.kind,
                "spec_yaml": step.spec_yaml,
                "spec_json": step.spec_json
            }
            for step in steps
        ]

@router.delete("/steps/{step_id}")
def delete_step(step_id: str):
    """Delete a step"""
    with SessionLocal() as db:
        step = db.get(models.Step, step_id)
        if not step:
            raise HTTPException(404, "Step not found")
        db.delete(step)
        db.commit()
        return {"ok": True}

@router.delete("/steps/{step_id}/cascade")
def delete_step_and_after(step_id: str):
    """Delete a step and all subsequent steps (ordinal > current step's ordinal)"""
    with SessionLocal() as db:
        # Get the step to find its ordinal and test_id
        step = db.get(models.Step, step_id)
        if not step:
            raise HTTPException(404, "Step not found")
        
        current_ordinal = step.ordinal
        test_id = step.test_id
        
        # Find all steps with ordinal >= current_ordinal in the same test
        steps_to_delete = db.scalars(
            select(models.Step)
            .where(models.Step.test_id == test_id)
            .where(models.Step.ordinal >= current_ordinal)
        ).all()
        
        # Delete all found steps (cascade will handle step_results)
        deleted_count = 0
        for step_to_delete in steps_to_delete:
            db.delete(step_to_delete)
            deleted_count += 1
        
        db.commit()
        
        return {
            "ok": True,
            "deleted_count": deleted_count,
            "deleted_ordinals": [s.ordinal for s in steps_to_delete]
        }

@router.put("/steps/{step_id}")
def update_step(step_id: str, kind: str = Body(None), spec_yaml: str = Body(None), spec_json: Dict[str, Any] = Body(None)):
    """Update a step"""
    with SessionLocal() as db:
        step = db.get(models.Step, step_id)
        if not step:
            raise HTTPException(404, "Step not found")
            
        if kind is not None:
            step.kind = kind
        if spec_yaml is not None:
            step.spec_yaml = spec_yaml
        if spec_json is not None:
            step.spec_json = spec_json
            
        db.commit()
        db.refresh(step)
        
        return {
            "id": step.id,
            "ordinal": step.ordinal,
            "kind": step.kind,
            "spec_yaml": step.spec_yaml,
            "spec_json": step.spec_json
        }