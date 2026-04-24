import re
import uuid
from typing import Dict, List, Optional, Tuple
from backend.assignment.models import User, Group, Expense, Settlement


class UserManager:
    def __init__(self):
        self._users: Dict[str, User] = {}
        self._emails: set = set()

    def create_user(self, name: str, email: str, phones: List[str] = None) -> User:
        if not name.strip():
            raise ValueError("Name cannot be empty")
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            raise ValueError("Invalid email format")
        if email in self._emails:
            raise ValueError(f"Email '{email}' already registered")
        user = User(
            user_id=str(uuid.uuid4())[:8],
            name=name.strip(),
            email=email,
            phone_numbers=phones or []
        )
        self._users[user.user_id] = user
        self._emails.add(email)
        return user

    def add_phone(self, user_id: str, phone: str) -> User:
        user = self._get_user(user_id)
        user.add_phone(phone)
        return user

    def _get_user(self, user_id: str) -> User:
        if user_id not in self._users:
            raise ValueError(f"User '{user_id}' not found")
        return self._users[user_id]

    def get_all(self) -> List[User]:
        return list(self._users.values())


class GroupManager:
    def __init__(self, user_manager: UserManager):
        self._groups: Dict[str, Group] = {}
        self._user_manager = user_manager

    def create_group(self, name: str, creator_id: str) -> Group:
        self._user_manager._get_user(creator_id)  # validate
        group = Group(
            group_id=str(uuid.uuid4())[:8],
            name=name.strip(),
            members={creator_id: "admin"}
        )
        self._groups[group.group_id] = group
        return group

    def add_member(self, group_id: str, user_id: str) -> Group:
        group = self._get_group(group_id)
        self._user_manager._get_user(user_id)
        group.add_member(user_id)
        return group

    def remove_member(self, group_id: str, user_id: str, requester_id: str) -> Group:
        group = self._get_group(group_id)
        if group.members.get(requester_id) != "admin":
            raise PermissionError("Only admin can remove members")
        group.remove_member(user_id)
        return group

    def _get_group(self, group_id: str) -> Group:
        if group_id not in self._groups:
            raise ValueError(f"Group '{group_id}' not found")
        return self._groups[group_id]

    def get_all(self) -> List[Group]:
        return list(self._groups.values())


class ExpenseManager:
    def __init__(self, user_manager: UserManager, group_manager: GroupManager):
        self._expenses: List[Expense] = []
        self._user_manager = user_manager
        self._group_manager = group_manager

    def add_expense(self, description: str, amount: float, paid_by: str,
                    group_id: str, split_type: str, split_data: Dict = None) -> Expense:
        # Validation
        if amount <= 0:
            raise ValueError("Expense amount must be positive")
        group = self._group_manager._get_group(group_id)
        if paid_by not in group.members:
            raise ValueError("Payer must be a group member")

        members = list(group.members.keys())
        splits = self._calculate_splits(amount, split_type, members, split_data or {})

        expense = Expense(
            expense_id=str(uuid.uuid4())[:8],
            description=description,
            amount=amount,
            paid_by=paid_by,
            group_id=group_id,
            split_type=split_type,
            splits=splits
        )
        self._expenses.append(expense)
        return expense

    # ALGORITHM 1: Split calculation (equal, exact, percentage)
    def _calculate_splits(self, amount: float, split_type: str,
                           members: List[str], split_data: Dict) -> Dict[str, float]:
        if split_type == "equal":
            share = round(amount / len(members), 2)
            return {uid: share for uid in members}

        elif split_type == "exact":
            if not split_data:
                raise ValueError("Exact split requires explicit amounts")
            total = sum(split_data.values())
            if abs(total - amount) > 0.01:
                raise ValueError(f"Exact splits sum to {total}, expected {amount}")
            return dict(split_data)

        elif split_type == "percentage":
            if not split_data:
                raise ValueError("Percentage split requires percentages")
            total_pct = sum(split_data.values())
            if abs(total_pct - 100) > 0.01:
                raise ValueError(f"Percentages sum to {total_pct}, must be 100")
            return {uid: round(amount * pct / 100, 2) for uid, pct in split_data.items()}

        else:
            raise ValueError(f"Unknown split type: {split_type}")

    def get_group_expenses(self, group_id: str) -> List[Expense]:
        return [e for e in self._expenses if e.group_id == group_id]


class BalanceEngine:
    def __init__(self, expense_manager: ExpenseManager):
        self._expense_manager = expense_manager

    # ALGORITHM 2: Net balance computation
    def compute_balances(self, group_id: str,
                         settlements: List[Settlement] = None) -> Dict[str, float]:
        """Returns net balance per user (positive = owed money, negative = owes money)."""
        balances: Dict[str, float] = {}
        expenses = self._expense_manager.get_group_expenses(group_id)

        for exp in expenses:
            payer = exp.paid_by
            balances[payer] = balances.get(payer, 0)
            for uid, share in exp.splits.items():
                balances[uid] = balances.get(uid, 0)
                if uid != payer:
                    balances[payer] += share    # payer is owed
                    balances[uid] -= share       # uid owes

        # Factor in settlements
        for s in (settlements or []):
            if s.group_id == group_id:
                balances[s.payer] = balances.get(s.payer, 0) + s.amount
                balances[s.payee] = balances.get(s.payee, 0) - s.amount

        return {k: round(v, 2) for k, v in balances.items()}

    # ALGORITHM 3: Debt simplification (minimize transactions)
    def simplify_debts(self, group_id: str,
                       settlements: List[Settlement] = None) -> List[Tuple[str, str, float]]:
        """Returns list of (debtor, creditor, amount) minimizing number of transactions."""
        balances = self.compute_balances(group_id, settlements)

        creditors = [(uid, bal) for uid, bal in balances.items() if bal > 0.01]
        debtors = [(uid, -bal) for uid, bal in balances.items() if bal < -0.01]

        creditors.sort(key=lambda x: -x[1])
        debtors.sort(key=lambda x: -x[1])

        transactions = []
        i, j = 0, 0
        while i < len(debtors) and j < len(creditors):
            debtor, debt = debtors[i]
            creditor, credit = creditors[j]
            pay = min(debt, credit)
            transactions.append((debtor, creditor, round(pay, 2)))

            debtors[i] = (debtor, round(debt - pay, 2))
            creditors[j] = (creditor, round(credit - pay, 2))

            if debtors[i][1] < 0.01:
                i += 1
            if creditors[j][1] < 0.01:
                j += 1

        return transactions


class SettlementModule:
    def __init__(self, balance_engine: BalanceEngine, group_manager: GroupManager):
        self._settlements: List[Settlement] = []
        self._balance_engine = balance_engine
        self._group_manager = group_manager

    def record_payment(self, payer: str, payee: str, amount: float, group_id: str) -> Settlement:
        if amount <= 0:
            raise ValueError("Settlement amount must be positive")
        self._group_manager._get_group(group_id)
        s = Settlement(
            settlement_id=str(uuid.uuid4())[:8],
            payer=payer,
            payee=payee,
            amount=amount,
            group_id=group_id
        )
        self._settlements.append(s)
        return s

    def get_settlements(self, group_id: str) -> List[Settlement]:
        return [s for s in self._settlements if s.group_id == group_id]

    def get_current_balances(self, group_id: str) -> Dict[str, float]:
        return self._balance_engine.compute_balances(group_id, self._settlements)

    def get_simplified_plan(self, group_id: str) -> List[Tuple[str, str, float]]:
        return self._balance_engine.simplify_debts(group_id, self._settlements)


class SplitApp:
    """Facade tying all modules together."""
    def __init__(self):
        self.users = UserManager()
        self.groups = GroupManager(self.users)
        self.expenses = ExpenseManager(self.users, self.groups)
        self.engine = BalanceEngine(self.expenses)
        self.settlements = SettlementModule(self.engine, self.groups)

    def demo(self):
        print("=== Splitwise Demo ===\n")
        ali   = self.users.create_user("Ali",   "ali@demo.com",  ["0300-1111111"])
        sara  = self.users.create_user("Sara",  "sara@demo.com", ["0300-2222222"])
        ahmed = self.users.create_user("Ahmed", "ahmed@demo.com")

        grp = self.groups.create_group("Trip Group", ali.user_id)
        self.groups.add_member(grp.group_id, sara.user_id)
        self.groups.add_member(grp.group_id, ahmed.user_id)

        # Ali pays 3000 for dinner (equal split)
        e1 = self.expenses.add_expense(
            "Dinner", 3000, ali.user_id, grp.group_id, "equal"
        )
        print(f"Expense: Dinner Rs.3000 paid by Ali, split equally")
        print(f"  Each pays: {e1.splits}\n")

        # Sara pays 1500 for fuel (equal split)
        e2 = self.expenses.add_expense(
            "Fuel", 1500, sara.user_id, grp.group_id, "equal"
        )
        print(f"Expense: Fuel Rs.1500 paid by Sara, split equally")
        print(f"  Each pays: {e2.splits}\n")

        print("--- Net Balances (+ = owed to you, - = you owe) ---")
        balances = self.settlements.get_current_balances(grp.group_id)
        um = {u.user_id: u.name for u in self.users.get_all()}
        for uid, bal in balances.items():
            print(f"  {um[uid]}: Rs.{bal}")

        print("\n--- Simplified Settlement Plan ---")
        plan = self.settlements.get_simplified_plan(grp.group_id)
        for debtor, creditor, amt in plan:
            print(f"  {um[debtor]} → pays Rs.{amt} → {um[creditor]}")

        # Partial settlement
        print("\n--- Ahmed pays Sara Rs.500 partial ---")
        self.settlements.record_payment(ahmed.user_id, sara.user_id, 500, grp.group_id)
        updated = self.settlements.get_current_balances(grp.group_id)
        for uid, bal in updated.items():
            print(f"  {um[uid]}: Rs.{bal}")


if __name__ == "__main__":
    SplitApp().demo()
