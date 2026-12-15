"""Real-rupee project and equity cash flows. Money is in INR crore."""

import math
from dataclasses import dataclass
from decimal import Decimal

import numpy as np


def field(values, key, low, high):
    number = float(values[key])
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f'{key} must be between {low} and {high}')
    return number


def optional(values, key, default, low, high):
    return field(values, key, low, high) if key in values else default


@dataclass(frozen=True)
class CapitalCosts:
    modules: float
    inverters: float
    bos: float
    epc: float
    land: float
    connection: float

    def breakdown(self, mw):
        return dict(modules=self.modules * mw, inverters=self.inverters * mw,
                    bos=self.bos * mw, epc=self.epc * mw, land=self.land, connection=self.connection)


def capital_costs(values):
    if 'cost' in values:
        legacy = field(values, 'cost', 0.01, 100)
    else:
        legacy = 3.5
    return CapitalCosts(
        optional(values, 'modules', legacy * 1.35 / 3.5, 0, 100),
        optional(values, 'inverters', legacy * 0.35 / 3.5, 0, 100),
        optional(values, 'bos', legacy * 1.20 / 3.5, 0, 100),
        optional(values, 'epc', legacy * 0.60 / 3.5, 0, 100),
        optional(values, 'land', 0, 0, 100000),
        field(values, 'connection', 0, 100000),
    )


def net_generation_factor(values):
    availability = optional(values, 'availability', 100, 0, 100) / 100
    curtailment = optional(values, 'curtailment', 0, 0, 100) / 100
    return availability * (1 - curtailment) * first_year_retention(values)


def first_year_retention(values):
    legacy = 'cost' in values and 'modules' not in values
    return 1 - optional(values, 'initial_degradation', 0 if legacy else 1, 0, 25) / 100


def budget_capacity(values, ceiling):
    budget = Decimal(str(field({'budget': ceiling}, 'budget', 0, 1e9)))
    costs = capital_costs(values)
    variable = (Decimal(str(field(values, 'cost', 0.01, 100))) if 'cost' in values and
                not any(key in values for key in ('modules', 'inverters', 'bos', 'epc')) else
                sum(Decimal(str(cost)) for cost in (costs.modules, costs.inverters, costs.bos, costs.epc)))
    fixed = Decimal(str(costs.land)) + Decimal(str(costs.connection))
    remaining = budget - fixed
    if remaining < 0:
        return dict(mw=0, capex=None, fixed=float(fixed))
    if variable:
        steps = (remaining * 1000) // variable
        mw = min(Decimal('50000'), steps / 1000)
    else:
        mw = Decimal('50000')
    return dict(mw=float(mw), capex=float(fixed + mw * variable) if mw else None, fixed=float(fixed))


def project_irr(cash):
    if cash[0] >= 0 or max(cash) <= 0:
        return None
    # Roots are discount factors x = 1 / (1 + IRR). A cash-flow
    # sequence can have multiple meaningful IRRs after a replacement.
    roots = np.polynomial.polynomial.polyroots(cash)
    factors = {round(float(root.real), 9) for root in roots
               if abs(root.imag) < 1e-8 and root.real > 0}
    if len(factors) != 1:
        return None
    factor = next(iter(factors))
    return 100 * (1 / factor - 1) if factor else None


def cash_taxes(revenue, opex, depreciation, rate, interest=0):
    return np.maximum(revenue - opex - depreciation - interest, 0) * rate


def financial_assessment(values, p50, p90, pr):
    """P50 and P90 are first operating-year net generation, in MWh."""
    mw = field(values, 'mw', 0.001, 50000)
    price = field(values, 'price', 0, 100)
    opex = field(values, 'opex', 0, 1000) * mw / 100
    rate = field(values, 'rate', 0, 50) / 100
    life = int(field(values, 'life', 1, 60))
    delay = int(field(values, 'delay', 0, 15))
    legacy = 'cost' in values and 'modules' not in values
    degradation = optional(values, 'annual_degradation', 0.5 if legacy else 0.4, 0, 10) / 100
    replacement_unit = optional(values, 'replacement_cost', 0 if legacy else 0.25, 0, 100)
    replacement_year = int(optional(values, 'replacement_year', 11, 1, 60))
    tax_rate = optional(values, 'tax', 0, 0, 60) / 100
    depreciation_years = int(optional(values, 'depreciation_years', 20, 1, 60))
    debt_share = optional(values, 'debt_share', 0, 0, 95) / 100
    interest_rate = optional(values, 'debt_rate', 8, 0, 50) / 100
    tenor = int(optional(values, 'debt_years', min(12, life), 1, 60))
    if debt_share and tenor > life:
        raise ValueError('Debt tenor cannot exceed operating life')

    breakdown = capital_costs(values).breakdown(mw)
    capex = sum(breakdown.values())
    operating = np.arange(life)
    years = operating + delay + 1
    first = first_year_retention(values)
    if legacy or values.get('degradation_mode') == 'compound':
        retention = (1 - degradation)**operating
    else:
        retention = np.maximum(0, first - degradation * operating) / first
    yield_profile = retention * 1000 / 1e7
    replacement = np.where(operating + 1 == replacement_year, replacement_unit * mw, 0)
    initial_depreciation = np.where(operating < depreciation_years,
                                    (capex - breakdown['land']) / depreciation_years, 0)
    replacement_life = max(1, min(depreciation_years, life - replacement_year + 1))
    replacement_depreciation = np.where(
        (operating + 1 >= replacement_year) & (operating + 1 < replacement_year + replacement_life),
        replacement_unit * mw / replacement_life, 0,
    )

    def operating_cash(energy, tariff, capital_scale=1):
        revenue = energy * yield_profile * tariff
        depreciation = initial_depreciation * capital_scale + replacement_depreciation
        taxes = cash_taxes(revenue, opex, depreciation, tax_rate)
        return revenue - opex - replacement - taxes

    discount = (1 + rate)**-years.astype(float)
    project = operating_cash(p50, price)
    cash = np.r_[-capex, np.zeros(delay), project]
    discounted = np.r_[-capex, np.zeros(delay), project * discount]
    path = np.cumsum(discounted)
    cumulative = np.cumsum(cash)
    crossings = np.flatnonzero(cumulative >= 0)
    payback = None
    if len(crossings):
        index = crossings[0]
        payback = float(index - 1 - cumulative[index - 1] / cash[index]) if index else 0

    def npv(energy=p50, tariff=price, capital_scale=1, discount_rate=rate):
        flows = operating_cash(energy, tariff, capital_scale)
        return float(np.dot(flows, (1 + discount_rate)**-years.astype(float)) - capex * capital_scale)

    discounted_energy = float(np.dot(p50 * yield_profile, discount))
    lcoe = (capex + np.dot(opex + replacement, discount)) / discounted_energy if discounted_energy else None
    breakeven = lcoe
    if tax_rate and lcoe is not None and lcoe > 0:
        low, high = lcoe, lcoe / (1 - tax_rate)
        for _ in range(60):
            mid = (low + high) / 2
            if npv(tariff=mid) < 0:
                low = mid
            else:
                high = mid
        breakeven = (low + high) / 2

    debt = capex * debt_share
    interest = np.zeros(life)
    service = np.zeros(life)
    if debt > 0:
        balance = debt * (1 + interest_rate)**delay
        payment = (balance * interest_rate / -math.expm1(-tenor * math.log1p(interest_rate))
                   if interest_rate else balance / tenor)
        for year in range(tenor):
            interest[year] = balance * interest_rate
            service[year] = payment if year + 1 < tenor else balance + interest[year]
            balance -= service[year] - interest[year]
        revenue = p50 * yield_profile * price
        taxes = cash_taxes(revenue, opex, initial_depreciation + replacement_depreciation, tax_rate, interest)
        cfads = revenue - opex - replacement - taxes
        equity = np.r_[debt - capex, np.zeros(delay), cfads - service]
        coverage = cfads[:tenor] / service[:tenor]
        debt_metrics = dict(amount=debt, equity=capex-debt, equity_irr=project_irr(equity),
                            dscr_min=float(coverage.min()), dscr_avg=float(coverage.mean()),
                            dscr_year=int(np.argmin(coverage)) + 1, dscr_annual=coverage.tolist())
    else:
        debt_metrics = None

    p90_npv = npv(p90)
    baseline = float(path[-1])
    tornado = [
        ('Tariff', npv(tariff=price * .9), npv(tariff=price * 1.1)),
        ('Upfront capex', npv(capital_scale=.9), npv(capital_scale=1.1)),
        ('Performance ratio', npv(p50 * .9), npv(p50 * min(1.1, 1 / pr))),
        ('Discount rate', npv(discount_rate=rate * .9), npv(discount_rate=rate * 1.1)),
        ('Weather yield', p90_npv, baseline),
    ]
    sensitivity = sorted(tornado, key=lambda row: abs(row[2] - row[1]), reverse=True)
    return dict(
        npv=round(baseline, 6), p90_npv=round(p90_npv, 6), flows=path.round(6).tolist(),
        payback=None if payback is None else round(payback, 1), capex=capex,
        capex_breakdown=breakdown, replacement_cost=float(replacement.sum()),
        replacement_year=replacement_year if replacement.sum() else None,
        irr=project_irr(cash), lcoe=float(lcoe) if lcoe is not None else None,
        breakeven_tariff=float(breakeven) if breakeven is not None else None,
        debt=debt_metrics, sensitivity=sensitivity,
        pr_high=min(110 * pr, 100),
    )
