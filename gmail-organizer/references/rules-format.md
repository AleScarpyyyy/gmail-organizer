# Rules file format

```json
{
  "archive": true,
  "categories": [
    {
      "name": "Purchases",
      "color": "green",
      "description": "Receipts, invoices, orders",
      "from": ["orders@shop.example", "billing.example"],
      "subject": ["order confirmation"],
      "query": ["from:store.example subject:receipt"],
      "not_from": ["ads@billing.example"],
      "archive": false
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `archive` (top level) | Required. `true`: sorted mail leaves the inbox. `false`: it only gets the label. |
| `name` | Required. The Gmail label. `Parent/Child` makes a nested label. |
| `color` | A hint for creating the label. Use the closest color the connector offers. |
| `description` | What belongs here. Used to sort mail that no rule matches. |
| `from` | Full addresses, or domains (which include their subdomains). |
| `subject` | Exact phrases to find in the subject. |
| `query` | Any Gmail search, for conditions that must hold together. |
| `not_from` | Senders to leave out of this category. |
| `archive` (category) | Optional. Overrides the top-level value. |

`from`, `subject` and `query` are alternatives: matching any one entry is enough. `not_from` always wins.

A category with none of them gets no filter, and the skill sorts its mail using the description. A category too long for one Gmail filter is split into several automatically.
