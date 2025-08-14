from fastapi import APIRouter, HTTPException, status
from typing import List
from pydantic import BaseModel

router = APIRouter()


class AgentResponse(BaseModel):
    id: str
    name: str
    description: str
    type: str
    is_active: bool


@router.get("/", response_model=List[AgentResponse])
async def get_agents():
    """Get list of available AI agents."""
    agents = [
        {
            "id": "1",
            "name": "Access Agent",
            "description": "Handles data source authentication and access",
            "type": "access",
            "is_active": True
        },
        {
            "id": "2", 
            "name": "Inventory Agent",
            "description": "Collects infrastructure data from various sources",
            "type": "inventory",
            "is_active": True
        },
        {
            "id": "3",
            "name": "Intelligent Inventory Analyzer",
            "description": "Analyzes infrastructure for optimization insights",
            "type": "analyzer",
            "is_active": True
        },
        {
            "id": "4",
            "name": "Compatibility Agent", 
            "description": "Maps OS and service compatibility for cloud migration",
            "type": "compatibility",
            "is_active": True
        },
        {
            "id": "5",
            "name": "Dependency Agent",
            "description": "Identifies service dependencies and relationships",
            "type": "dependency", 
            "is_active": True
        },
        { 
            "id": "6",
            "name": "Cost Analyzer Agent",
            "description": "Calculates TCO and cost optimization opportunities",
            "type": "cost",
            "is_active": True
        },
        {
            "id": "7",
            "name": "Modernization Agent",
            "description": "Identifies cloud-native modernization opportunities",
            "type": "modernization",
            "is_active": True
        },
        {
            "id": "8",
            "name": "Migration Planning Agent",
            "description": "Creates phased migration roadmaps and timelines",
            "type": "migration",
            "is_active": True
        },
        {
            "id": "9",
            "name": "Reporting Agent",
            "description": "Generates comprehensive reports in multiple formats",
            "type": "reporting",
            "is_active": True
        }
    ]
    
    return [AgentResponse(**agent) for agent in agents]


@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    """Get detailed agent information."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Agent details not yet implemented"
    )