#!/usr/bin/env python3
"""Gate da execução agendada. Uso:
  gate.py --agora ISO --lock-criado ISO [--lock-max-h 3] [--finais-mais-novos-que-lock N] [--marcador-status "COMPLETO v7"] [--pasta-existe 0|1] [--marcador-existe 0|1] [--finais-existentes N]
Datas em ISO-8601 UTC (ex.: 2026-12-18T12:07:00Z). Saída: código 0 = pode editar; 3 = ABORTAR (lock vivo);
4 = lock provavelmente VENCIDO/ÓRFÃO (sessão interativa já entregou): não editar, avisar Rafael para apagar o lock.
6 = JÁ ENTREGUE: finais/ já tem final _vN (sessão interativa), sem lock: não re-renderizar nem sobrescrever; só resumir, aprimorar a skill e avisar Rafael.
5 = SEM PACK/MARCADOR ainda: reagendar (09:30, 10:00, 10:30 BRT); às 10:30 BRT ou depois, parar e avisar Rafael."""
import argparse, datetime as d, sys
p = argparse.ArgumentParser()
p.add_argument('--agora', required=True); p.add_argument('--lock-criado')
p.add_argument('--lock-max-h', type=float, default=3.0)
p.add_argument('--finais-mais-novos-que-lock', type=int, default=0)
p.add_argument('--pasta-existe', type=int, default=1); p.add_argument('--marcador-existe', type=int, default=1)
p.add_argument('--finais-existentes', type=int, default=0)
a = p.parse_args()
t = lambda s: d.datetime.fromisoformat(s.replace('Z', '+00:00'))
if not a.pasta_existe or not a.marcador_existe:
    # hora BRT = UTC-3
    brt = t(a.agora) - d.timedelta(hours=3)
    fim = (brt.hour, brt.minute) >= (10, 30)
    print('PARAR: sem marcador às %s BRT; avisar Rafael.' % brt.strftime('%H:%M') if fim else
          'AGUARDAR: sem pasta/marcador às %s BRT; reagendar (09:30/10:00/10:30).' % brt.strftime('%H:%M'))
    sys.exit(5)
if not a.lock_criado and a.finais_existentes > 0:
    print(f'JA_ENTREGUE: {a.finais_existentes} final(is) já em finais/ e sem lock. Não re-renderizar; resumir e avisar Rafael.'); sys.exit(6)
if not a.lock_criado:
    print('OK: sem lock'); sys.exit(0)
idade = (t(a.agora) - t(a.lock_criado)).total_seconds() / 3600
if a.finais_mais_novos_que_lock > 0:
    print(f'ORFAO: lock com {idade:.1f} h e {a.finais_mais_novos_que_lock} final(is)/pos mais novos que ele. Não editar; avisar Rafael.'); sys.exit(4)
if idade < a.lock_max_h:
    print(f'ABORTAR: lock com {idade:.1f} h (< {a.lock_max_h} h). Não mexer em finais/.'); sys.exit(3)
print(f'OK: lock vencido ({idade:.1f} h).'); sys.exit(0)
