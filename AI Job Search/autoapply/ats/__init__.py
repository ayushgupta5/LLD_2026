"""Portal adapters, keyed by the `ats_type` stored on each company."""

from .amazon import AmazonAdapter
from .ashby import AshbyAdapter
from .atlassian import AtlassianAdapter
from .google import GoogleAdapter
from .greenhouse import GreenhouseAdapter
from .jibe import JibeAdapter
from .jobfeed import JobFeedAdapter
from .lever import LeverAdapter
from .oracle_hcm import OracleHcmAdapter
from .phonepe import PhonePeAdapter
from .teamtailor import TeamtailorAdapter
from .smartrecruiters import SmartRecruitersAdapter
from .workday import WorkdayAdapter

ADAPTERS = {a.name: a for a in (
    GreenhouseAdapter(), LeverAdapter(), AshbyAdapter(), SmartRecruitersAdapter(), WorkdayAdapter(),
    AmazonAdapter(), GoogleAdapter(), AtlassianAdapter(), JobFeedAdapter(), OracleHcmAdapter(), PhonePeAdapter(),
    JibeAdapter(), TeamtailorAdapter(),
)}
