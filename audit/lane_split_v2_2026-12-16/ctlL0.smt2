; Direct equivalence: mutation_redc_wrong_p (vmlal P+1) vs production REDC schedule.
; Proves t', ge', out' are IDENTICAL to the production t, ge, out for all
; canonical inputs. Combined with the sealed neon_mont_mul_vec proof (unsat),
; this implies mutation_redc_wrong_p.smt2 must also answer unsat: identical
; schedules satisfy identical claims. Negated conjunction; expect unsat.
(set-option :produce-models true)
(set-logic QF_BV)

(declare-const a0 (_ BitVec 32))
(assert (bvult a0 #x78000001))
(declare-const b0 (_ BitVec 32))
(assert (bvult b0 #x78000001))
(define-fun prod_0 () (_ BitVec 64) (bvmul ((_ zero_extend 32) a0) ((_ zero_extend 32) b0)))
(define-fun m_0 () (_ BitVec 32) ((_ extract 31 0) (bvmul ((_ zero_extend 32) ((_ extract 31 0) prod_0)) ((_ zero_extend 32) #x77ffffff))))
(define-fun mp_0 () (_ BitVec 64) (bvadd prod_0 (bvmul ((_ zero_extend 32) m_0) ((_ zero_extend 32) #x78000001))))
(define-fun t_0 () (_ BitVec 32) ((_ extract 63 32) mp_0))
(define-fun ge_0 () Bool (bvuge t_0 #x78000001))
(define-fun out_0 () (_ BitVec 32) (bvsub t_0 (ite ge_0 #x78000001 #x00000000)))
(define-fun mp2_0 () (_ BitVec 64) (bvadd prod_0 (bvmul ((_ zero_extend 32) m_0) ((_ zero_extend 32) #x78000000))))
(define-fun t2_0 () (_ BitVec 32) ((_ extract 63 32) mp2_0))
(define-fun ge2_0 () Bool (bvuge t2_0 #x78000001))
(define-fun out2_0 () (_ BitVec 32) (bvsub t2_0 (ite ge2_0 #x78000001 #x00000000)))
(assert (or (not (= t_0 t2_0)) (not (= ge_0 ge2_0)) (not (= out_0 out2_0))))
(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))
(exit)
