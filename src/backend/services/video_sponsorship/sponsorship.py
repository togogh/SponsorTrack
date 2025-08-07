from pydantic import UUID4
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.all import Sponsorship, SponsoredSegment
from backend.repositories.all import SponsorshipRepository, GeneratedSponsorshipRepository
from backend.schemas.all import MetadataJson, SponsorshipCreate, GeneratedSponsorshipCreate
from backend.services.generators.get_generator import get_generator
from backend.core.settings import generator_settings
import json


async def get_sponsorships(
    sponsorship_repo: SponsorshipRepository,
    session: AsyncSession,
    video_id: UUID4 = None,
    sponsored_segment_id: UUID4 = None,
) -> list[Sponsorship]:
    if sponsored_segment_id and video_id:
        raise ValueError("Only provide one kind of id.")

    if sponsored_segment_id:
        sponsorships = await sponsorship_repo.get_by_segment_id(sponsored_segment_id, session)
    elif video_id:
        sponsorships = await sponsorship_repo.get_by_video_id(video_id, session)
    else:
        raise ValueError("At least one id must be given.")

    return sponsorships


async def create_prompt(metadata: MetadataJson, segment: SponsoredSegment):
    metadata_json = {
        "channel": metadata.channel,
        "video_description": metadata.description,
        "video_upload_date": metadata.upload_date,
        "video_language": metadata.language,
        "segment_subtitles": segment.subtitles,
    }
    prompt = f"""
        I have a sponsored segment cut from a Youtube video. Here's a json containing information about this segment:

        ```json
        {json.dumps(metadata_json)}
        ```
        
        I want you to return a json with the following information:

        sponsor_name: Sponsor's name
        sponsor_description: Sponsor's products and services
        sponsor_offer: The specific discount or promo provided by the sponsor, if any
        sponsor_links: List of hyperlinks related to the sponsor, such as affiliate links, homepages, or links to the offer, if any. Make sure these start with http or https
        sponsor_coupon_code: Coupon code, if any

        There may be more than one sponsor in the segment, so please make sure the highest level of the json is a list. Use the subtitles to determine which sponsors belong to this segment, by making sure the sponsor name is mentioned in the subtitles.
        
        The subtitles might be auto-generated sometimes, so it might have typos. Double check the other fields to get the right spelling.

        Please respond with the json enclosed in a ```json ``` markdown code block.
    """
    return prompt


async def create_sponsorships(
    sponsored_segments: list[SponsoredSegment],
    metadata: MetadataJson,
    sponsorship_repo: SponsorshipRepository,
    generated_sponsorship_repo: GeneratedSponsorshipRepository,
    session: AsyncSession,
) -> list[Sponsorship]:
    sponsorships = []
    generator = get_generator()
    for sponsored_segment in sponsored_segments:
        prompt = await create_prompt(metadata, sponsored_segment)
        sponsorships_generated = await generator.extract_sponsor_info(prompt)
        for sponsorship in sponsorships_generated:
            sponsorship_create = SponsorshipCreate(
                sponsor_name=sponsorship["sponsor_name"],
                sponsor_description=sponsorship["sponsor_description"],
                sponsor_links=sponsorship["sponsor_links"],
                sponsor_coupon_code=sponsorship["sponsor_coupon_code"],
                sponsor_offer=sponsorship["sponsor_offer"],
                sponsored_segment_id=sponsored_segment.id,
            )
            sponsorship = await sponsorship_repo.add(sponsorship_create, session)
            generated_data = {
                "sponsor_name": sponsorship.sponsor_name,
                "sponsor_description": sponsorship.sponsor_description,
                "sponsor_links": sponsorship.sponsor_links,
                "sponsor_coupon_code": sponsorship.sponsor_coupon_code,
                "sponsor_offer": sponsorship.sponsor_offer,
                "sponsorship_id": sponsorship.id,
                "generator": generator_settings.GENERATOR,
                "model": generator.model,
                "prompt": prompt,
            }
            if hasattr(generator, "provider"):
                generated_data["provider"] = generator.provider

            generated_sponsorship_create = GeneratedSponsorshipCreate(**generated_data)
            await generated_sponsorship_repo.add(generated_sponsorship_create, session)
            sponsorships.append(sponsorship)
    return sponsorships
