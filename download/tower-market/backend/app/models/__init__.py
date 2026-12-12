"""ثبت همهٔ مدل‌ها در متادیتا — import این ماژول کافی است."""
from app.models.approval import ApprovalRequest
from app.models.charges import (ChargeAssessment, ChargePayment, ChargeSchedule, ChargeTariff,
                               FinanceAccount, FinanceEntry)
from app.models.audit import AuditLog
from app.models.cart import Cart, CartItem
from app.models.catalog import Offer, OfferVersion, Product, ProductReview, ProductVariant
from app.models.comms import Dispute, Notification
from app.models.delivery import Delivery
from app.models.fulfillment import (CustodyEvent, CustodyPosition, FulfillmentGroup,
                                    FulfillmentItem, FulfillmentNode, NodeCapability,
                                    NodeOperator, NodePickupWindow, NodeWindowReservation,
                                    SellerNodeAgreementVersion, StockMovement)
from app.models.enums import (  # noqa: F401 — دسترسی راحت
    AgreementStatus, AssessmentStatus, AppealStatus, ApprovalStatus, ApprovalType, CapabilityKey,
    AssignmentStatus, CartStatus, CaseCategory, ChargeMethod, ChargeSource, CustodyEventType,
    EntryStatus, FeatureStatus, FinanceKind, GroupStatus, MarketRoleExtended,
    MatchConfidence, MovementStatus, MovementType, NodeFeeMode, NodeFeePayer,
    NodeService, OfferCaseStatus,
    PanelDecisionMode, PanelMemberRole, PanelTermStatus, PolicyStatus, PriceFetchJobStatus,
    PriceSourceKind, PriceSourceStatus, PriceSubmissionStatus, ReviewOutcome, ReviewPath,
    ReviewVoteChoice, RuleScope,
    CasePriority, CaseStatus, DeliveryMethod, DeliveryStatus, DisputeStatus, FeedbackStatus,
    FollowupStatus, IntegrationDirection, IntegrationEventStatus, LedgerAccount, MarketRole,
    MembershipStatus, MessageTemplate, ModerationActionType,
    ModerationStatus, OfferStatus, OrderStatus, PaymentStatus, ProductSource,
    PromotionStatus, RefundStatus, ReputationDimension, ReservationStatus, RestrictionStatus,
    ScoreStatus, SellerLevel, SellerOrderStatus, SellerProfileStatus, SettlementStatus,
    SurveyConfidentiality, SurveyKind, SurveyQuestionType, SurveyStatus, SupplyItemStatus, SupplySource,
    TariffMode, TopupStatus, WalletStatus, WalletTxKind, WelfareCampaignStatus,
)
from app.models.feature_policy import (FeatureDefinition, FeatureGlobalConstraint, FeaturePilotEnrollment,
                                       FeaturePolicyVersion, FeatureRule)
from app.models.governance import (
    CampaignCommitment, CaseAppeal, CaseAssignment, CaseDecision, CaseEvidence,
    ConflictDeclaration, DeliveryDiscrepancy, DisputeCase, FundUsageResolution,
    GoodsReceipt, InteractionRestriction, LedgerEntry, ModerationAction, PolicyAcceptance,
    PolicyVersion, ProductFeedback, SensitiveAccessLog, StructuredMessage,
    SupplierQuote, WelfareCampaign,
)
from app.models.integration import ExternalMapping, IntegrationConfig, IntegrationEvent
from app.models.inventory import ExternalCatalogCache, InventoryBalance, InventoryReservation
from app.models.market import Category, Market, MarketRules, Membership, RoleAssignment, Unit
from app.models.offer_review import (OfferReviewAppeal, OfferReviewAssignment, OfferReviewCase,
                                     OfferReviewDecision, OfferReviewVote, ReviewPanel,
                                     ReviewPanelMember, ReviewPanelTerm, ReviewRubricVersion)
from app.models.order import Order, OrderItem, SellerOrder
from app.models.payment import IdempotencyKey, Payment, Refund, Settlement
from app.models.price_watch import (PriceFetchJob, PriceLinkSubmission, PriceObservation,
                                    PriceSource, ProductPriceMatch)
from app.models.progression import (CapabilityGrant, PromotionApplication, PromotionReview,
                                    QualificationRecord, RoleLevelPolicy, TrainingCompletion)
from app.models.reputation import (PerformanceEvent, ScoringPolicyVersion, ScoreAppeal,
                                   ScoreSnapshot)
from app.models.seller import SellerPermission, SellerProfile
from app.models.survey import (Survey, SurveyBallot, SurveyEligibleVoter, SurveyFollowupAction,
                               SurveyParticipation, SurveyQuestion, SurveyResponse,
                               SurveyResultSnapshot)
from app.models.user import OtpRequest, RefreshTokenRecord, User
from app.models.wallet import WalletAccount, WalletTopup, WalletTransaction

__all__ = [
    "ApprovalRequest", "AuditLog", "Cart", "CartItem", "Offer", "OfferVersion", "Product",
    "ProductReview", "ProductVariant", "Dispute", "Notification", "Delivery",
    "ExternalMapping", "IntegrationConfig", "IntegrationEvent",
    "ExternalCatalogCache", "InventoryBalance", "InventoryReservation",
    "Category", "Market", "MarketRules", "Membership", "RoleAssignment", "Unit",
    "Order", "OrderItem", "SellerOrder", "IdempotencyKey", "Payment", "Refund", "Settlement",
    "SellerPermission", "SellerProfile", "OtpRequest", "RefreshTokenRecord", "User",
    "CampaignCommitment", "CaseAppeal", "CaseAssignment", "CaseDecision", "CaseEvidence",
    "ConflictDeclaration", "DeliveryDiscrepancy", "DisputeCase", "FundUsageResolution",
    "GoodsReceipt", "InteractionRestriction", "LedgerEntry", "ModerationAction",
    "PolicyAcceptance", "PolicyVersion", "ProductFeedback", "SensitiveAccessLog",
    "StructuredMessage", "SupplierQuote", "WelfareCampaign",
    "PerformanceEvent", "ScoringPolicyVersion", "ScoreAppeal", "ScoreSnapshot",
    "CapabilityGrant", "PromotionApplication", "PromotionReview", "QualificationRecord",
    "RoleLevelPolicy", "TrainingCompletion",
    "Survey", "SurveyBallot", "SurveyEligibleVoter", "SurveyFollowupAction",
    "SurveyParticipation", "SurveyQuestion", "SurveyResponse", "SurveyResultSnapshot",
    "WalletAccount", "WalletTopup", "WalletTransaction",
    "ChargeTariff", "ChargeSchedule", "ChargeAssessment", "ChargePayment",
    "FinanceAccount", "FinanceEntry",
    "FulfillmentNode", "NodeOperator", "NodeCapability", "SellerNodeAgreementVersion",
    "FulfillmentGroup", "FulfillmentItem", "StockMovement", "CustodyPosition", "CustodyEvent",
    "FeatureDefinition", "FeatureGlobalConstraint", "FeaturePolicyVersion", "FeatureRule",
    "FeaturePilotEnrollment",
    "ReviewPanel", "ReviewPanelTerm", "ReviewPanelMember", "ReviewRubricVersion",
    "OfferReviewCase", "OfferReviewAssignment", "OfferReviewVote", "OfferReviewDecision",
    "OfferReviewAppeal",
    "PriceSource", "PriceLinkSubmission", "PriceObservation", "ProductPriceMatch", "PriceFetchJob",
]
