"""
IFRS SQLAlchemy models for financial reporting compliance.
Covers IFRS 9, 10, 15, 16, IAS 16, IAS 28, IAS 36.
"""
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey,
    Text, Boolean, Date
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

IFRSBase = declarative_base()


class Subsidiary(IFRSBase):
    """
    IFRS 10 — Consolidated Financial Statements.
    Represents entities in the group structure.
    """
    __tablename__ = "ifrs_subsidiaries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    country = Column(String(100), nullable=False)
    currency = Column(String(10), nullable=False)
    ownership_percentage = Column(Float, nullable=False)
    consolidation_method = Column(String(50), nullable=False)  # full / equity / proportionate
    acquisition_date = Column(Date, nullable=True)
    acquisition_cost = Column(Float, default=0.0)
    goodwill = Column(Float, default=0.0)
    nci_percentage = Column(Float, default=0.0)
    total_assets = Column(Float, default=0.0)
    total_liabilities = Column(Float, default=0.0)
    net_revenue = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)

    # Relationships
    accounts = relationship("Account", back_populates="subsidiary")
    fixed_assets = relationship("FixedAsset", back_populates="subsidiary")
    leases = relationship("Lease", back_populates="subsidiary")
    revenue_contracts = relationship("RevenueContract", back_populates="subsidiary")
    receivables = relationship("Receivable", back_populates="subsidiary")
    ifrs_adjustments = relationship("IFRSAdjustment", back_populates="subsidiary")


class Account(IFRSBase):
    """
    Chart of accounts with IFRS mapping for trial balance.
    Supports multi-entity / multi-currency reporting.
    """
    __tablename__ = "ifrs_accounts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)
    ifrs_category = Column(String(50), nullable=False)  # Assets/Liabilities/Equity/Revenue/Expenses/COGS
    ifrs_line_item = Column(String(200), nullable=False)
    balance = Column(Float, default=0.0)
    comparative_balance = Column(Float, default=0.0)
    currency = Column(String(10), default="USD")
    year = Column(Integer, nullable=False)
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)

    subsidiary = relationship("Subsidiary", back_populates="accounts")


class FixedAsset(IFRSBase):
    """
    IAS 16 — Property, Plant and Equipment.
    """
    __tablename__ = "ifrs_fixed_assets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    asset_category = Column(String(100), nullable=False)
    acquisition_date = Column(Date, nullable=False)
    acquisition_cost = Column(Float, nullable=False)
    residual_value = Column(Float, default=0.0)
    useful_life_years = Column(Integer, nullable=False)
    depreciation_method = Column(String(50), default="straight_line")  # straight_line / declining_balance
    accumulated_depreciation = Column(Float, default=0.0)
    carrying_amount = Column(Float, nullable=False)
    location = Column(String(200), nullable=True)
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)

    subsidiary = relationship("Subsidiary", back_populates="fixed_assets")


class Lease(IFRSBase):
    """
    IFRS 16 — Leases.
    Stores right-of-use assets and lease liabilities.
    """
    __tablename__ = "ifrs_leases"

    id = Column(Integer, primary_key=True, index=True)
    lease_name = Column(String(200), nullable=False)
    asset_type = Column(String(100), nullable=False)
    commencement_date = Column(Date, nullable=False)
    lease_term_months = Column(Integer, nullable=False)
    monthly_payment = Column(Float, nullable=False)
    annual_payment = Column(Float, nullable=False)
    incremental_borrowing_rate = Column(Float, nullable=False)  # as decimal e.g. 0.06
    rou_asset = Column(Float, default=0.0)
    lease_liability = Column(Float, default=0.0)
    currency = Column(String(10), default="USD")
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)
    is_active = Column(Boolean, default=True)

    subsidiary = relationship("Subsidiary", back_populates="leases")


class RevenueContract(IFRSBase):
    """
    IFRS 15 — Revenue from Contracts with Customers.
    """
    __tablename__ = "ifrs_revenue_contracts"

    id = Column(Integer, primary_key=True, index=True)
    contract_number = Column(String(50), nullable=False, unique=True)
    customer_name = Column(String(200), nullable=False)
    total_transaction_price = Column(Float, nullable=False)
    contract_date = Column(Date, nullable=False)
    currency = Column(String(10), default="USD")
    is_active = Column(Boolean, default=True)
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)

    subsidiary = relationship("Subsidiary", back_populates="revenue_contracts")
    performance_obligations = relationship("PerformanceObligation", back_populates="contract")


class PerformanceObligation(IFRSBase):
    """
    IFRS 15 — Performance Obligations within a contract.
    """
    __tablename__ = "ifrs_performance_obligations"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("ifrs_revenue_contracts.id"), nullable=False)
    description = Column(String(300), nullable=False)
    standalone_selling_price = Column(Float, nullable=False)
    allocated_revenue = Column(Float, default=0.0)
    recognition_method = Column(String(50), nullable=False)  # point_in_time / over_time
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    percentage_complete = Column(Float, default=0.0)
    revenue_recognized = Column(Float, default=0.0)

    contract = relationship("RevenueContract", back_populates="performance_obligations")


class Receivable(IFRSBase):
    """
    IFRS 9 — Financial Instruments.
    Trade receivables with ECL staging and provisioning.
    """
    __tablename__ = "ifrs_receivables"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(200), nullable=False)
    invoice_number = Column(String(50), nullable=False, unique=True)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    original_amount = Column(Float, nullable=False)
    outstanding_amount = Column(Float, nullable=False)
    days_overdue = Column(Integer, default=0)
    ecl_stage = Column(Integer, default=1)  # 1, 2, or 3
    ecl_provision = Column(Float, default=0.0)
    ecl_rate = Column(Float, default=0.015)
    currency = Column(String(10), default="USD")
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)

    subsidiary = relationship("Subsidiary", back_populates="receivables")


class IntercompanyTransaction(IFRSBase):
    """
    IFRS 10 — Intercompany transactions for consolidation elimination.
    """
    __tablename__ = "ifrs_intercompany_transactions"

    id = Column(Integer, primary_key=True, index=True)
    from_entity = Column(String(200), nullable=False)
    to_entity = Column(String(200), nullable=False)
    transaction_type = Column(String(50), nullable=False)  # sales/loans/management_fees/dividends
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    transaction_date = Column(Date, nullable=False)
    year = Column(Integer, nullable=False)
    profit_in_inventory = Column(Float, default=0.0)
    is_eliminated = Column(Boolean, default=False)


class EquityInvestment(IFRSBase):
    """
    IAS 28 — Investments in Associates and Joint Ventures.
    """
    __tablename__ = "ifrs_equity_investments"

    id = Column(Integer, primary_key=True, index=True)
    investee_name = Column(String(200), nullable=False)
    ownership_percentage = Column(Float, nullable=False)
    acquisition_cost = Column(Float, nullable=False)
    carrying_value = Column(Float, nullable=False)
    share_of_profit = Column(Float, default=0.0)
    dividends_received = Column(Float, default=0.0)
    currency = Column(String(10), default="USD")


class IFRSAdjustment(IFRSBase):
    """
    IFRS transition and period-end adjustments (journal entries).
    """
    __tablename__ = "ifrs_adjustments"

    id = Column(Integer, primary_key=True, index=True)
    adjustment_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    debit_account = Column(String(200), nullable=False)
    credit_account = Column(String(200), nullable=False)
    amount = Column(Float, nullable=False)
    year = Column(Integer, nullable=False)
    ifrs_standard = Column(String(20), nullable=False)
    subsidiary_id = Column(Integer, ForeignKey("ifrs_subsidiaries.id"), nullable=True)

    subsidiary = relationship("Subsidiary", back_populates="ifrs_adjustments")
