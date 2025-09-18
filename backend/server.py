from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

# Load environment variables
load_dotenv()

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database configuration
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# Pydantic models
class ImageRequest(BaseModel):
    prompt: str
    session_id: Optional[str] = None

class ImageEditRequest(BaseModel):
    prompt: str
    image_base64: str
    session_id: Optional[str] = None

class GeneratedImage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    prompt: str
    image_base64: str
    mime_type: str = "image/png"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    session_id: Optional[str] = None
    operation_type: str = "generate"  # "generate" or "edit"

class ImageResponse(BaseModel):
    success: bool
    message: str
    images: List[dict] = []
    session_id: str

class GalleryResponse(BaseModel):
    success: bool
    images: List[GeneratedImage]
    total: int

@app.get("/")
async def root():
    return {"message": "Nano Banana Image Generator API", "status": "running"}

@app.post("/api/generate-image", response_model=ImageResponse)
async def generate_image(request: ImageRequest):
    """Generate images using Gemini nano banana model"""
    try:
        # Create session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Create LLM chat instance
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message="You are an expert image generator that creates beautiful, detailed images based on user prompts."
        )
        chat.with_model("gemini", "gemini-2.5-flash-image-preview").with_params(modalities=["image", "text"])
        
        # Create message for image generation
        msg = UserMessage(text=request.prompt)
        
        # Generate image
        text, images = await chat.send_message_multimodal_response(msg)
        
        if not images:
            raise HTTPException(status_code=400, detail="No images were generated")
        
        # Process and save generated images
        saved_images = []
        for i, img in enumerate(images):
            image_data = GeneratedImage(
                prompt=request.prompt,
                image_base64=img['data'],
                mime_type=img['mime_type'],
                session_id=session_id,
                operation_type="generate"
            )
            
            # Save to database
            await db.generated_images.insert_one(image_data.dict())
            saved_images.append({
                "id": image_data.id,
                "image_base64": image_data.image_base64,
                "mime_type": image_data.mime_type,
                "created_at": image_data.created_at
            })
        
        return ImageResponse(
            success=True,
            message=f"Successfully generated {len(saved_images)} image(s)",
            images=saved_images,
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating image: {str(e)}")

@app.post("/api/edit-image", response_model=ImageResponse)
async def edit_image(request: ImageEditRequest):
    """Edit existing images using Gemini nano banana model"""
    try:
        # Create session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Create LLM chat instance
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message="You are an expert image editor that modifies images based on user instructions."
        )
        chat.with_model("gemini", "gemini-2.5-flash-image-preview").with_params(modalities=["image", "text"])
        
        # Create message for image editing
        msg = UserMessage(
            text=request.prompt,
            file_contents=[ImageContent(request.image_base64)]
        )
        
        # Edit image
        text, images = await chat.send_message_multimodal_response(msg)
        
        if not images:
            raise HTTPException(status_code=400, detail="No edited images were generated")
        
        # Process and save edited images
        saved_images = []
        for i, img in enumerate(images):
            image_data = GeneratedImage(
                prompt=request.prompt,
                image_base64=img['data'],
                mime_type=img['mime_type'],
                session_id=session_id,
                operation_type="edit"
            )
            
            # Save to database
            await db.generated_images.insert_one(image_data.dict())
            saved_images.append({
                "id": image_data.id,
                "image_base64": image_data.image_base64,
                "mime_type": image_data.mime_type,
                "created_at": image_data.created_at
            })
        
        return ImageResponse(
            success=True,
            message=f"Successfully edited and generated {len(saved_images)} image(s)",
            images=saved_images,
            session_id=session_id
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error editing image: {str(e)}")

@app.get("/api/gallery", response_model=GalleryResponse)
async def get_gallery(session_id: Optional[str] = None, limit: int = 20, skip: int = 0):
    """Get gallery of generated images"""
    try:
        # Build query
        query = {}
        if session_id:
            query["session_id"] = session_id
        
        # Get images from database
        cursor = db.generated_images.find(query).sort("created_at", -1).skip(skip).limit(limit)
        images = await cursor.to_list(length=limit)
        
        # Get total count
        total = await db.generated_images.count_documents(query)
        
        # Convert to response model
        image_objects = [GeneratedImage(**img) for img in images]
        
        return GalleryResponse(
            success=True,
            images=image_objects,
            total=total
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching gallery: {str(e)}")

@app.delete("/api/image/{image_id}")
async def delete_image(image_id: str):
    """Delete a specific image"""
    try:
        result = await db.generated_images.delete_one({"id": image_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Image not found")
        
        return {"success": True, "message": "Image deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting image: {str(e)}")

@app.get("/api/sessions")
async def get_sessions():
    """Get all unique session IDs"""
    try:
        # Get unique session IDs
        sessions = await db.generated_images.distinct("session_id")
        sessions = [s for s in sessions if s]  # Filter out None values
        
        # Get session details
        session_details = []
        for session_id in sessions:
            # Get first and last image for each session
            first_image = await db.generated_images.find_one(
                {"session_id": session_id}, 
                sort=[("created_at", 1)]
            )
            last_image = await db.generated_images.find_one(
                {"session_id": session_id}, 
                sort=[("created_at", -1)]
            )
            
            # Count images in session
            count = await db.generated_images.count_documents({"session_id": session_id})
            
            session_details.append({
                "session_id": session_id,
                "image_count": count,
                "first_created": first_image["created_at"] if first_image else None,
                "last_created": last_image["created_at"] if last_image else None,
                "latest_prompt": last_image["prompt"] if last_image else None
            })
        
        # Sort by latest activity
        session_details.sort(key=lambda x: x["last_created"] or "", reverse=True)
        
        return {
            "success": True,
            "sessions": session_details
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching sessions: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)