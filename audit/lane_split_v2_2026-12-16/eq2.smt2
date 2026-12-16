; Direct equivalence: mutation_redc_wrong_p (vmlal P+1) vs production REDC schedule.
; Proves t', ge', out' are IDENTICAL to the production t, ge, out for all
; canonical inputs. Combined with the sealed neon_mont_mul_vec proof (unsat),
; this implies mutation_redc_wrong_p.smt2 must also answer unsat: identical
; schedules satisfy identical claims. Negated conjunction; expect unsat.
(set-option :produce-models true)
(set-logic QF_BV)

(declare-const a2 (_ BitVec 32))
(assert (bvult a2 #x78000001))
(declare-const b2 (_ BitVec 32))
(assert (bvult b2 #x78000001))
(define-fun prod_2 () (_ BitVec 64) (bvmul ((_ zero_extend 32) a2) ((_ zero_extend 32) b2)))
(define-fun m_2 () (_ BitVec 32) ((_ extract 31 0) (bvmul ((_ zero_extend 32) ((_ extract 31 0) prod_2)) ((_ zero_extend 32) #x77ffffff))))
(define-fun mp_2 () (_ BitVec 64) (bvadd prod_2 (bvmul ((_ zero_extend 32) m_2) ((_ zero_extend 32) #x78000001))))
(define-fun t_2 () (_ BitVec 32) ((_ extract 63 32) mp_2))
(define-fun ge_2 () Bool (bvuge t_2 #x78000001))
(define-fun out_2 () (_ BitVec 32) (bvsub t_2 (ite ge_2 #x78000001 #x00000000)))
(define-fun mp2_2 () (_ BitVec 64) (bvadd prod_2 (bvmul ((_ zero_extend 32) m_2) ((_ zero_extend 32) #x78000002))))
(define-fun t2_2 () (_ BitVec 32) ((_ extract 63 32) mp2_2))
(define-fun ge2_2 () Bool (bvuge t2_2 #x78000001))
(define-fun out2_2 () (_ BitVec 32) (bvsub t2_2 (ite ge2_2 #x78000001 #x00000000)))
(assert (or (not (= t_2 t2_2)) (not (= ge_2 ge2_2)) (not (= out_2 out2_2))))
(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))
(exit)
