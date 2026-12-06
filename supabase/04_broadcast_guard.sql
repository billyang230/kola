-- 可樂測試服：聊天／全服通知防灌
-- 前端本來就限制「每則 100 字、2 秒一則」，但用 F12 直接呼叫資料庫可以繞過。
-- 這份把同樣的規則放到伺服器端，另外擋掉冒用別人角色名稱說話。
-- 用法：Supabase 後台 → SQL Editor → New query → 整份貼上 → Run（可重複執行）

create or replace function public.trg_broadcast_guard() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_name   text;
  v_last   timestamptz;
  v_count  int;
begin
  -- 只接受遊戲會用到的種類
  if new.kind not in ('chat', 'drop', 'enhance', 'duel') then
    raise exception '不支援的廣播種類：%', new.kind;
  end if;

  -- 時間一律以伺服器為準、user_id 一律是本人（避免偽造）
  new.created_at := now();
  new.user_id := auth.uid();
  if new.user_id is null then raise exception 'not signed in'; end if;

  -- 整筆資料大小上限（正常一則只有一兩百 bytes）
  if new.data is null or jsonb_typeof(new.data) <> 'object' or octet_length(new.data::text) > 2000 then
    raise exception '廣播內容格式不正確或太長';
  end if;

  if new.kind = 'chat' then
    -- 聊天：文字 1～100 字，去掉頭尾空白
    if coalesce(length(btrim(new.data->>'text')), 0) = 0 then
      raise exception '聊天內容不能是空的';
    end if;
    if length(new.data->>'text') > 100 then
      raise exception '聊天內容最多 100 字';
    end if;

    -- 冒名檢查：說話的角色名如果是「別人帳號」的角色，就擋掉
    v_name := new.data->>'user';
    if v_name is not null and exists (
      select 1 from public.rankings r where r.name = v_name and r.user_id <> new.user_id
    ) and not exists (
      select 1 from public.rankings r where r.name = v_name and r.user_id = new.user_id
    ) then
      raise exception '不能用別人的角色名稱說話';
    end if;

    -- 頻率：兩則至少間隔 1.5 秒、每分鐘最多 15 則
    select max(created_at), count(*) filter (where created_at > now() - interval '1 minute')
      into v_last, v_count
      from public.broadcasts
     where user_id = new.user_id and kind = 'chat' and created_at > now() - interval '1 minute';
    if v_last is not null and v_last > now() - interval '1.5 seconds' then
      raise exception '說話太快了';
    end if;
    if v_count >= 15 then
      raise exception '一分鐘內說太多話了，請稍後再試';
    end if;
  else
    -- 掉寶／強化／決鬥通知：每分鐘最多 30 則（正常遊玩遠低於這個數字）
    select count(*) into v_count
      from public.broadcasts
     where user_id = new.user_id and kind <> 'chat' and created_at > now() - interval '1 minute';
    if v_count >= 30 then
      raise exception '全服通知太頻繁';
    end if;
  end if;

  return new;
end $$;

drop trigger if exists broadcast_guard_trg on public.broadcasts;
create trigger broadcast_guard_trg before insert on public.broadcasts
  for each row execute function public.trg_broadcast_guard();

-- 頻率檢查用的索引
create index if not exists broadcasts_user_time_idx on public.broadcasts (user_id, created_at desc);

-- 玩家不能改、不能刪已經送出的廣播（原本就沒開 policy，這裡再明確收回權限）
revoke update, delete on public.broadcasts from authenticated, anon;
