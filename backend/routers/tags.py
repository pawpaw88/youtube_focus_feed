"""Tag-related API endpoints."""

import logging
from typing import List

from fastapi import APIRouter, HTTPException

from backend.models import (
    TagDefinitionResponse, 
    CreateTagDefinitionRequest, 
    UpdateTagDefinitionRequest
)
from backend.database import get_database
from backend.services.tagger import get_tagger

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/tags", response_model=List[TagDefinitionResponse])
async def get_tags():
    """Get all defined tags with their keyword rules and colors."""
    try:
        db = await get_database()
        tags = await db.get_tag_definitions()
        
        return [TagDefinitionResponse(**tag) for tag in tags]
    
    except Exception as e:
        logger.error(f"Error fetching tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tags", response_model=TagDefinitionResponse)
async def create_tag(request: CreateTagDefinitionRequest):
    """Create a new tag definition."""
    try:
        db = await get_database()
        
        # Check if tag name already exists
        existing_tags = await db.get_tag_definitions()
        existing_names = [tag['name'].lower() for tag in existing_tags]
        
        if request.name.lower() in existing_names:
            raise HTTPException(
                status_code=400, 
                detail=f"Tag '{request.name}' already exists"
            )
        
        # Create the tag
        await db.create_tag_definition(request.name, request.keywords, request.color)
        
        # Get the created tag to return
        tags = await db.get_tag_definitions()
        created_tag = next((tag for tag in tags if tag['name'] == request.name), None)
        
        if not created_tag:
            raise HTTPException(status_code=500, detail="Failed to create tag")
        
        return TagDefinitionResponse(**created_tag)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating tag: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/tags/{tag_id}", response_model=TagDefinitionResponse)
async def update_tag(tag_id: int, request: UpdateTagDefinitionRequest):
    """Update a tag definition (name, keywords, color)."""
    try:
        db = await get_database()
        
        # Check if tag exists
        existing_tags = await db.get_tag_definitions()
        tag_to_update = next((tag for tag in existing_tags if tag['id'] == tag_id), None)
        
        if not tag_to_update:
            raise HTTPException(status_code=404, detail="Tag not found")
        
        # Check if new name conflicts with existing names (excluding current tag)
        existing_names = [
            tag['name'].lower() 
            for tag in existing_tags 
            if tag['id'] != tag_id
        ]
        
        if request.name.lower() in existing_names:
            raise HTTPException(
                status_code=400, 
                detail=f"Tag name '{request.name}' already exists"
            )
        
        # Update the tag
        await db.update_tag_definition(tag_id, request.name, request.keywords, request.color)
        
        # If the tag name changed, we might want to retag videos
        # This could be done in the background or as a separate endpoint
        
        # Get the updated tag to return
        tags = await db.get_tag_definitions()
        updated_tag = next((tag for tag in tags if tag['id'] == tag_id), None)
        
        if not updated_tag:
            raise HTTPException(status_code=500, detail="Failed to update tag")
        
        return TagDefinitionResponse(**updated_tag)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating tag {tag_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/tags/{tag_id}")
async def delete_tag(tag_id: int):
    """Delete a tag definition."""
    try:
        db = await get_database()
        
        # Check if tag exists
        existing_tags = await db.get_tag_definitions()
        tag_to_delete = next((tag for tag in existing_tags if tag['id'] == tag_id), None)
        
        if not tag_to_delete:
            raise HTTPException(status_code=404, detail="Tag not found")
        
        # Delete the tag
        await db.delete_tag_definition(tag_id)
        
        # Note: We're not removing the tag from existing videos/channels
        # Those will still have the tag name in their JSON arrays
        # This could be handled by a cleanup job if needed
        
        return {
            "status": "success", 
            "message": f"Tag '{tag_to_delete['name']}' deleted"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting tag {tag_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tags/retag-all")
async def retag_all_videos():
    """Re-run auto-tagging on all videos (useful after tag definition changes)."""
    try:
        tagger = await get_tagger()
        updated_count = await tagger.retag_all_videos()
        
        return {
            "status": "success", 
            "message": f"Re-tagged {updated_count} videos",
            "updated_count": updated_count
        }
    
    except Exception as e:
        logger.error(f"Error re-tagging videos: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tags/suggest")
async def suggest_tags(text: str):
    """Suggest tags for given text (useful for UI auto-suggestions)."""
    try:
        tagger = await get_tagger()
        suggestions = await tagger.suggest_tags_for_text(text)
        
        return {"suggestions": suggestions}
    
    except Exception as e:
        logger.error(f"Error suggesting tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))