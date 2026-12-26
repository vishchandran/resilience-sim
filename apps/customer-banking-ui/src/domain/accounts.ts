export interface Account {
  account_id: string
  currency: string
  status: 'ACTIVE' | 'BLOCKED' | 'CLOSED'
}

export interface AccountList {
  accounts: Array<Account>
}

export interface AccountBalance {
  account_id: string
  currency: string
  posted_balance: string
  reserved_balance: string
  available_balance: string
  as_of: string
}

export interface Posting {
  journal_id: string
  transaction_id?: string | null
  direction: 'DEBIT' | 'CREDIT'
  amount: string
  currency: string
  posted_at: string
  posting_id: string
}

export interface PostingHistory {
  postings: Array<Posting>
  next_cursor: string | null
}

export interface BankingPort {
  listAccounts(): Promise<AccountList>
  getBalance(accountId: string): Promise<AccountBalance>
  getHistory(accountId: string, cursor?: string): Promise<PostingHistory>
}

export class BankingError extends Error {
  readonly status: number

  constructor(status: number) {
    super('Banking request unsuccessful')
    this.name = 'BankingError'
    this.status = status
  }
}
