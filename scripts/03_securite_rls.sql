/*
    Row-level security on the Gold table (SQL analytics endpoint of LH_NordicDecor)

    Rule: each store manager only sees the returns of their own store.
    Store accounts follow the pattern <store>@nordicdecor.com (e.g. mons@nordicdecor.com -> 'Mons').
    The data admin account sees every row.

    Run once, in this order, from the SQL analytics endpoint.
*/

-- 1. A dedicated schema keeps security objects apart from the data
CREATE SCHEMA Securite;
GO

-- 2. Filter function: returns a row (access granted) when the current user may see the store
CREATE FUNCTION Securite.FiltreMagasin(@Magasin_Ligne VARCHAR(50))
RETURNS TABLE
WITH SCHEMABINDING
AS
RETURN
    SELECT 1 AS AccesAutorise
    WHERE LOWER(USER_NAME()) = LOWER(@Magasin_Ligne) + '@nordicdecor.com'
       OR USER_NAME() = 'data.admin@nordicdecor.com';  -- replace with your own admin account
GO

-- 3. Apply the filter to the Gold table
CREATE SECURITY POLICY Securite.Policy_Retours_Gold
ADD FILTER PREDICATE Securite.FiltreMagasin(Magasin)
ON dbo.gold_retours_valorises
WITH (STATE = ON);
GO
