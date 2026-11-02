"""Independent physical laws, quadratures, ODEs and ray propagation for legacy models."""
import json
import math
from pathlib import Path
import random
import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp
from scipy.optimize import minimize_scalar
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.registry import registry
from re_rl.tasks.physics.constants import get_constant

COVERAGE=json.loads((Path(__file__).resolve().parents[1]/'re_rl/tasks/remaining_execution_coverage.json').read_text())
NAMES=[name for name,row in COVERAGE.items() if '/physics/' in row['source']]


def close(a,b,rtol=2e-10,atol=1e-300):
    assert math.isfinite(float(a)) and math.isfinite(float(b))
    assert float(a)==pytest.approx(float(b),rel=rtol,abs=atol)


def locals_from_trace(t):
    state={}
    for e in t.algorithm_trace:
        if e.get('function')=='solve' or e.get('function','').startswith(('_solve_','_calculate')):
            state.update(e.get('changes',{}))
    return state


def independent_check(name,t):
    v=locals_from_trace(t);k=getattr(t,'task_type',None)
    if name=='beats':close(v['f'],abs(complex(t.f1,t.f2).real-complex(t.f1,t.f2).imag))
    elif name=='blackbody_radiation':
        if k=='wien':close(v['lam']*t.T,2.897771955e-3)
        elif k=='temperature_from_wien':close(v['T']*t.lam,2.897771955e-3)
        else:close(v['P']/t.A/t.sigma,t.T**4)
    elif name=='calorimetry_mix':
        if k=='equilibrium_temp':
            temperature=v['T'];rows=t.rows
        else:
            temperature=t._Teq;rows=t.rows+[(t.m_x,t.c_x,v['Tx'])]
        terms=[m*c*(temperature-initial) for m,c,initial in rows]
        assert abs(math.fsum(terms))<=1e-9*max(1,sum(abs(x) for x in terms))
    elif name=='center_of_mass':
        points=np.asarray(t.positions);m=np.asarray(t.masses)
        assert [t.x_cm,t.y_cm]==pytest.approx(np.average(points,axis=0,weights=m),abs=.000500001)
    elif name=='circular_dynamics':
        if k=='centripetal_force':close(v['F']*t.r,t.m*t.v**2)
        else:close(v['v']**2/t.r,t.g*(t.mu if k=='car_turn' else 1))
    elif name=='composite_inertia':
        if k=='point_masses':close(v['I'],np.dot([r*r for m,r in t.pairs],[m for m,r in t.pairs]))
        else:close(v['I'],math.fsum(i+m*d*d for i,m,d in t.rows))
    elif name=='doppler_effect':
        if k in ('approaching','receding'):
            emitted_period=1/t.f0
            wavelength=(t.c_sound+(-1 if k=='approaching' else 1)*t.vs)*emitted_period
            close(v['f']*wavelength,t.c_sound)
        else:close((v['lambda_obs']/t.lambda0-1)*t.c_light,t.v_galaxy*1000,rtol=1e-9)
    elif name=='entropy':
        if k=='isothermal':expected=quad(lambda volume:t.n*t.R/volume,1,t.ratio)[0]
        elif k=='heat_transfer':expected=quad(lambda heat:1/t.T,0,t.Q)[0]
        else:
            initial=[t.T1+273.15,t.T2+273.15];final=np.average(initial,weights=[t.m1,t.m2])
            expected=sum(quad(lambda temperature:mass*4186/temperature,start,final)[0] for start,mass in zip(initial,[t.m1,t.m2]))
        close(v['dS'],expected,rtol=1e-9)
    elif name=='gas_work':
        if k=='first_law':close(v['dU']+t.W,t.Q)
        else:
            pressure=(lambda volume:t.P) if k=='isobaric_work' else (lambda volume:t.n*get_constant('R')*t.T/volume)
            close(v['W'],quad(pressure,t.V1,t.V2)[0])
    elif name=='gauss_law':
        if k=='sphere_field':close(v['E']*4*math.pi*t.r*t.r,t.Q/t.eps0,rtol=1e-8)
        elif k=='enclosed_charge':close(v['Q']/t.eps0,t.flux)
        else:close(v['flux']*t.eps0,t.Q)
    elif name=='interference':
        if k=='double_slit':close(v['delta_x']/t.L*t.d*1e-3,t.wavelength*1e-9)
        elif k=='thin_film':close(v['delta'],2*t.n*t.t)
        else:
            expected=math.floor(t.d*1e6/t.wavelength)
            assert any(abs(float(x)-expected)<1e-9 for x in getattr(t,'_answer_numbers',[]) or [v.get('m_max',-99)])
    elif name=='kinetic_theory':
        if k=='rms_speed':close(t.M*v['v']**2/2,1.5*t.R*t.T)
        elif k=='mean_ke':close(v['E']/(t.k_B*t.T),1.5)
        else:close(v['U']/(t.n*t.R*t.T),1.5)
    elif name=='kirchhoff_laws':
        currents=t._answer_numbers
        if k=='single_loop':close(currents[0]*(t.R1+t.R2),t.E1-t.E2)
        else:
            i1,i2,i3=v['I1'],v['I2'],v['I3']
            close(i1+i2,i3);close(i1*t.R1+i3*t.R3,t.E1);close(i2*t.R2+i3*t.R3,t.E2)
    elif name=='magnetic_force':
        if k=='lorentz_force':close(v['F']/t.q,t.v*t.B)
        elif k=='radius':close(t.q*t.v*t.B,t.m*t.v*t.v/v['r'])
        else:close(v['T']/(2*math.pi),t.m/(t.q*t.B))
    elif name=='mean_free_path':
        if k=='mean_free_path':close(v['lam']*math.sqrt(2)*math.pi*t.d*t.d*t.P,get_constant('k_B')*t.T)
        elif k=='number_density':close(v['n']*get_constant('k_B')*t.T,t.P)
        else:close(v['z']*t.lam,t.v)
    elif name=='polarization':
        if k=='brewster':close(math.tan(math.radians(v['theta_B'])),t.n)
        else:
            amplitude=math.sqrt(t.I0/(2 if k=='two_polarizers' else 1))*math.cos(math.radians(t.angle))
            close(v['I'] if k=='malus' else v['I2'],amplitude**2)
    elif name=='radiation_pressure':
        if k=='photon_momentum':close(v['p_val']*t.lam,t.h)
        else:close(v['P']*t.c,t.I*(1 if k=='pressure_absorbing' else 2))
    elif name=='relativistic_energy':
        energy=v['KE']+t.m*t.c*t.c if k=='kinetic' else v['E']
        momentum=t.p if k=='energy_momentum' else energy*t.beta/t.c
        close(energy**2-(momentum*t.c)**2,(t.m*t.c*t.c)**2,rtol=2e-9)
    elif name=='rl_circuits':
        if k=='time_constant':close(v['tau']*t.R,t.L)
        elif k=='final_current':close(v['I']*t.R,t.E)
        else:
            solution=solve_ivp(lambda time,current:[(t.E-t.R*current[0])/t.L],(0,t.t),[0],rtol=1e-10,atol=1e-12)
            close(v['i'],solution.y[0,-1],rtol=1e-8)
    elif name=='rolling_motion':
        if k=='final_speed':close(.5*(1+t.k)*v['v']**2,t.g*t.h)
        elif k=='incline_acceleration':close((1+t.k)*v['a'],t.g*math.sin(math.radians(t.angle)))
        else:close(v['frac']/(1-v['frac']),t.k)
    elif name=='sound_intensity':
        if k=='decibel':close(10**(v['beta']/10)*1e-12,t.I)
        elif k=='intensity_from_db':close(10*math.log10(v['I']/1e-12),t.beta)
        else:close(4*math.pi*t.r*t.r*v['I'],t.P)
    elif name=='standing_waves':
        wavelength=t.v/v['f'];close(t.L/wavelength,t.n/(4 if k=='pipe_closed' else 2))
        if k=='pipe_closed':assert t.n%2==1
    elif name=='statics_equilibrium':
        if k=='lever':close(v['F2']*t.d2,t.F1*t.d1)
        else:
            close(v['R1']+v['R2'],t.W+t.P);close(v['R2']*t.L,t.W*t.L/2+t.P*t.a)
    elif name=='surface_tension':
        if k=='capillary_rise':close(v['h']*t.rho*get_constant('g')*math.pi*(t.r*1e-3)**2,2*math.pi*t.r*1e-3*t.sigma)
        elif k=='laplace_pressure':close(v['dP']*t.r*1e-3,t.k*t.sigma)
        else:close(v['F'],t.sigma*2*t.L*1e-2)
    elif name=='terminal_velocity':
        if k=='stokes_velocity':close(6*math.pi*t.eta*t.r*1e-3*v['v'],4/3*math.pi*(t.r*1e-3)**3*(t.rho_s-t.rho_f)*get_constant('g'))
        elif k=='drag_force':close(v['F'],6*math.pi*t.eta*t.r*1e-3*t.v)
        else:close(.5*t.rho*t.C*t.A*v['v']**2,t.m*get_constant('g'))
    elif name=='thermal_expansion':
        if k=='linear':close(v['dL']/(t.L*t.dT),t.alpha)
        else:close(v['dV']/(t.V*t.dT),3*t.alpha)
    elif name=='thermodynamic_cycles':
        if k=='carnot_efficiency':close((1-v['eta'])*t.T1,t.T2)
        elif k=='work_from_heat':close(v['A']+v['Q2'],t.Q1);close(v['A']/t.Q1,t.eta/100)
        else:close(v['COP']*(t.T1-t.T2),t.T2)
    elif name=='transformer':
        if k=='voltage_ratio':close(v['U2']/t.N2,t.U1/t.N1)
        elif k=='current_ratio':close(v['I2']*t.N2,t.I1*t.N1)
        else:close(v['eta']*t.P1/100,t.P2)
    elif name=='velocity_addition':close(math.atanh(v['u']),math.atanh(t.v)+math.atanh(t.w))
    elif name=='wheatstone_bridge':
        if k=='unknown_resistance':close(v['Rx']*t.R1,t.R2*t.R3)
        else:
            potentials=np.linalg.solve(np.diag([1/t.R1+1/t.R2,1/t.R3+1/t.R4]),[t.U/t.R1,t.U/t.R3])
            close(v['Uout'],potentials[0]-potentials[1])
    elif name=='abcd_optics':
        def ray(height,slope):
            for kind,value in t.elements:
                if kind=='space':height+=value*slope
                else:slope-=height/value
            return height,slope
        first=ray(1.,0.);second=ray(0.,1.)
        assert np.allclose(v['M'],np.column_stack([first,second]))
        if k=='effective_focal':close(v['f']*first[1],-1)
        else:
            # Rays from the same object point converge at the image plane.
            a=ray(1.,0.);b=ray(1.+t.s,1.)
            close(a[0]+v['di']*a[1],b[0]+v['di']*b[1])
            if k=='magnification':close(v['m'],a[0]+v['di']*a[1])
    elif name=='astrophysics':
        if k=='orbital_velocity':close(v['v']**2/t.r,t.G*t.M/t.r**2)
        elif k=='escape_velocity':close(v['v_esc']**2/2,t.G*t.M/t.R)
        elif k=='kepler_third':close(4*math.pi**2*v['r']**3/t.T**2,t.G*t.M,rtol=1e-8)
        elif k=='gravitational_force':close(v['F']*t.r*t.r,t.G*t.M*t.m)
        else:close(v['r_s']*t.c*t.c,2*t.G*t.M)
    elif name=='bohr_model':
        if k in ('energy_level','ionization'):close(v['E_n']*t.n*t.n,t.E1)
        elif k=='orbit_radius':close(v['r_n']/t.n**2,t.a0)
        else:close(t.h*t.c/(v['wavelength']*1e-9),abs(t.E1/t.n1**2-t.E1/t.n2**2)*t.eV)
    elif name=='capacitors':
        if k=='charge':close(v['q']/t.C,t.U)
        elif k=='energy':close(v['W'],quad(lambda charge:charge/t.C,0,t.C*t.U)[0])
        elif k=='parallel':close(v['C_total']*t.U,sum(c*t.U for c in t.capacitors))
        else:close(sum(v['C_total']/c for c in t.capacitors),1)
    elif name=='circuits':
        if k=='ohms_law':close(v['U'],t.I*t.R)
        elif k=='find_current':close(v['I']*t.R,t.U)
        elif k=='find_resistance':close(v['R']*t.I,t.U)
        elif k=='power_circuit':close(v['P']/t.U,t.I)
        elif k=='series':close(v['R_total'],np.sum(t.resistors))
        else:close(sum(1/r for r in t.resistors)*v['R_total'],1)
    elif name=='de_broglie':
        if k=='momentum':close(v['p']*t.wavelength*1e-9,t.h)
        else:
            mass=t.PARTICLES[t.particle if k=='wavelength' else 'electron']['mass']
            energy=(t.E if k=='wavelength' else t.U)*t.eV
            close((t.h/v['wavelength'])**2/(2*mass),energy)
            if k=='electron_velocity':close(v['approx'],v['wavelength']*1e9,rtol=.001)
    elif name=='diffraction':
        if k=='resolving_power':close(v['R']/t.m,t.N_total)
        else:
            sine=(1 if k=='single_slit' else t.m)*t.wavelength*1e-9/(t.a*1e-6 if k=='single_slit' else 1e-3/t.N_lines)
            if sine<=1:close(math.sin(math.radians(v['theta'])),sine)
            else:assert 'theta' not in v
    elif name=='dimensional_analysis':
        expected={'E = mv²/2':(1,2,-2),'T = 2π√(l/g)':(0,0,1),'F = mv':(1,1,-1),
                  'P = F/S':(1,-1,-2),'v = at²':(0,1,0),'A = Fs':(1,2,-2)}
        assert t.right_dimensions==expected[t.formula_expression]
        assert t.formula_data['correct']==(t.left_dimensions==expected[t.formula_expression])
        assert 'formula_data' not in t.computation_inputs
    elif name=='elastic_chain':
        velocity=t.v0;previous=t.m0;count=len(t.masses) if k=='last_velocity' else t.k
        for mass in t.masses[:count]:
            # Energy after eliminating the first body's velocity by momentum.
            roots=np.roots([mass+mass*mass/previous,-2*mass*velocity,0.])
            velocity=max(roots);previous=mass
        close(v['v'],velocity,rtol=1e-8)
    elif name=='elasticity':
        if k=='stress':close(v['sigma']*t.A*1e-6,t.F)
        elif k=='strain':close(v['eps']*t.L,t.dL*1e-3)
        elif k=='young_modulus':close(v['E']*t.eps,t.sigma)
        else:close(v['dL']*t.A*1e-6*t.E,t.F*t.L)
    elif name=='electromagnetic_induction':
        if k=='emf_flux_change':close(v['emf'],t.B*t.A*2*math.pi*t.f*math.cos(2*math.pi*t.f*t.t))
        elif k=='emf_moving_rod':close(v['emf']/t.L,t.v*t.B)
        else:close(v['emf_max'],t.N*t.B*t.A*2*math.pi*t.f)
    elif name=='electrostatics':
        if k=='coulomb':close(v['F']*t.r*t.r,t.k*abs(t.q1*t.q2))
        elif k=='electric_field':close(v['E']*t.r*t.r,t.k*abs(t.q))
        elif k=='potential':close(v['phi'],quad(lambda r:t.k*t.q/(r*r),t.r,np.inf)[0],rtol=1e-8)
        else:close(v['A'],quad(lambda x:t.q*t.E,0,t.d)[0])
    elif name=='fluids':
        if k=='pressure':close(v['P_total']-t.P0,t.rho*t.g*t.h)
        elif k=='archimedes':close(v['F_a'],t.rho*t.g*t.V)
        elif k=='bernoulli':close(v['v2']**2/2,t.v1**2/2+t.g*t.h)
        elif k=='continuity':close(v['v2']*t.A2,t.v1*t.A1)
        else:close(v['F2']/t.A2,t.F1/t.A1)
    elif name=='gas_laws':
        if k=='ideal_gas':close(v['P']*t.V/1000,t.n*t.R*t.T)
        elif k=='isothermal':close(v['P2']*t.V2,t.P1*t.V1)
        elif k=='isobaric':close(v['V2']/t.T2,t.V1/t.T1)
        elif k=='isochoric':close(v['P2']/t.T2,t.P1/t.T1)
        else:close(v['P2']*t.V2/t.T2,t.P1*t.V1/t.T1)
    elif name=='inclined_plane':
        force=t.mass*t.g*(math.sin(math.radians(t.angle))-t.mu*math.cos(math.radians(t.angle)))
        close(t.mass*t.acceleration,force)
        close(math.tan(math.radians(t.min_angle)),t.mu)
        close(t.velocity_at_bottom**2/2,max(0,force/t.mass*t.length))
    elif name=='magnetism':
        if k=='lorentz_force':close(v['F'],np.linalg.norm(np.cross([t.v,0,0],[t.B*math.cos(math.radians(t.angle)),t.B*math.sin(math.radians(t.angle)),0]))*t.q)
        elif k=='cyclotron':close(v['r']*t.q*t.B,t.m*t.v);close(v['T']*t.q*t.B,2*math.pi*t.m)
        elif k=='solenoid':close(v['B']*t.L,t.mu_0*t.n*t.I)
        elif k=='ampere_force':close(v['F'],t.B*t.I*t.L*math.sin(math.radians(t.angle)))
        else:close(v['Phi'],t.B*t.S*math.cos(math.radians(t.angle)))
    elif name=='nuclear':
        if k=='radioactive_decay':close(math.log(v['N_t']/t.N0),-math.log(2)*t.t/t.t_half)
        elif k=='half_life':close(t.N0*2**(-t.t/v['t_half']),t.N_final)
        elif k=='activity':close(v['activity']*t.t_half,t.N0*math.log(2))
        else:
            close(v['mass_defect']+t.mass,t.Z*t.M_PROTON+(t.A-t.Z)*t.M_NEUTRON)
            if k=='binding_energy':close(v['binding_energy']/t.A,v['binding_per_nucleon'])
    elif name=='optics':
        if k=='snell':
            if t.n1*math.sin(math.radians(t.angle1))<=t.n2:close(t.n1*math.sin(math.radians(t.angle1)),t.n2*math.sin(math.radians(v['theta2'])))
        elif k=='critical_angle':
            if t.n1>t.n2:close(t.n1*math.sin(math.radians(v['theta_c'])),t.n2)
        elif k=='thin_lens':
            if t.d!=t.f:close(1/t.d+1/v['f_prime'],1/t.f)
        elif k=='mirror':
            if 2*t.d!=t.R:close(1/t.d+1/v['f_prime'],2/t.R)
        else:close(v['magnification']*t.d_obj,abs(t.f_img))
    elif name=='pair_production':
        threshold=2*get_constant('m_e')*get_constant('c')**2
        if k=='threshold_energy':close(t._answer_numbers[0]*t.MEV_J,threshold)
        elif k=='threshold_wavelength':close(get_constant('h')*get_constant('c')/t._answer_numbers[0],threshold)
        else:close((t.E-t._answer_numbers[0])*t.MEV_J,threshold)
    elif name=='phase_transitions':
        substance=t.SUBSTANCES[t.substance]
        if k=='heating_with_phase':
            expected=quad(lambda T:t.m*substance['c_solid'],t.T1,0)[0]+t.m*substance['lambda']*1000+quad(lambda T:t.m*substance['c_liquid'],0,t.T2)[0]
        else:expected=t.m*1000*substance['lambda' if k=='melting' else 'L']
        close(v['Q'],expected)
    elif name=='pv_cycle':
        if k=='net_work':
            expected=0
            for (x1,y1),(x2,y2) in zip(t.points,t.points[1:]+t.points[:1]):
                expected+=quad(lambda u:(y1+(y2-y1)*u)*(x2-x1),0,1)[0]
        else:expected=quad(lambda u:(t.P1+(t.P2-t.P1)*u)*(t.V2-t.V1),0,1)[0]
        close(v['W'],expected,rtol=1e-8)
    elif name=='quantum':
        if k=='photoelectric':
            if t.h*t.freq>t.work_function*t.e:close(v['E_kinetic_eV']*t.e+t.work_function*t.e,t.h*t.freq)
        elif k=='compton':close(v['delta_lambda'],t.h/(t.m_e*t.c)*(1-math.cos(math.radians(t.angle))))
        elif k=='de_broglie':close(v['wavelength']*t.mass*t.velocity,t.h)
        elif k=='hydrogen_atom':close(v['wavelength']*abs(-13.6/t.n2**2+13.6/t.n1**2)*t.e,t.h*t.c)
        elif k=='uncertainty':close(v['delta_p']*2*t.delta_x,t.h/(2*math.pi))
        else:close(v['E_n']*8*t.m_e*t.box_length**2,t.n**2*t.h**2)
    elif name=='radioactive_decay':
        if k=='remaining':close(v['fraction'],2**(-t.t/t.T))
        elif k=='activity':close(v['A']/t.A0,2**(-t.t/t.T))
        elif k=='age':close(2**(-v['t_age']/t.T),t.percent/100)
        else:close(v['lam']*t.T,math.log(2))
    elif name=='rc_circuits':
        close(t.tau,t.R*t.C*1e-3)
        if k!='time_constant':
            initial=t.Q0 if k=='discharging' else 0
            voltage=0 if k=='discharging' else t.E
            sol=solve_ivp(lambda time,q:[(t.C*voltage-q[0])/(t.R*t.C*1e-3)],(0,t.t),[initial],rtol=1e-11,atol=1e-12)
            close(v['Q'],sol.y[0,-1],rtol=1e-9)
    elif name=='relativity':
        close(v['gamma']**2*(1-t.beta**2),1)
        if k=='time_dilation':close(v['t']/v['gamma'],t.t0)
        elif k=='length_contraction':close(v['L']*v['gamma'],t.L0)
        elif k=='mass_energy':close(v['E']/t.m,t.c**2)
        elif k=='relativistic_momentum':close(v['p']/(t.m*t.v),v['gamma'])
    elif name=='rotational_dynamics':
        if k=='moment_of_inertia':close(v['I_calc'],t.SHAPES[t.shape]['factor']*t.mass*t.radius**2)
        elif k=='angular_acceleration':close(v['epsilon']*t.I,t.M_torque)
        elif k=='rotational_energy':close(v['E'],quad(lambda omega:t.I*omega,0,t.omega)[0])
        else:close(v['L'],t.I*t.omega)
    elif name=='series_parallel_network':
        # Independent nodal network solver for the resistor interpretation.
        serial_sum=t.task_type in ('resistor','spring','thermal')
        # The declared spring convention is parallel addition, unlike resistors.
        if t.task_type=='spring':serial_sum=False
        def reference(node):
            if node[0]=='leaf':return float(node[1])
            a,b=reference(node[1]),reference(node[2])
            return a+b if (node[0]=='series')==serial_sum else 1/(1/a+1/b)
        close(t._answer_numbers[0],reference(t.tree))
    elif name=='uncertainty_principle':
        if k=='position_momentum':close(v['dp']*2*t.dx*1e-9,t.h_bar)
        elif k=='energy_time':close(v['dE_eV']*t.eV*2*t.tau,t.h_bar)
        else:
            def energy(scale):
                radius=scale*1e-11
                return (t.h_bar**2/(2*t.m_e*radius**2)-get_constant('k_e')*t.eV**2/radius)/t.eV
            optimum=minimize_scalar(energy,bounds=(1,20),method='bounded')
            close(v['a0'],optimum.x*1e-11,rtol=1e-5)
    else:raise AssertionError('missing_independent_physics_oracle:'+name)


@pytest.mark.parametrize('name',NAMES)
@pytest.mark.parametrize('level',[1,5,10])
@pytest.mark.parametrize('seed',[0,17,31])
def test_physical_laws(name,level,seed):
    for kind in getattr(registry[name],'TASK_TYPES',[None]):
        random.seed(seed)
        kwargs=dict(language='en',difficulty=level)
        if kind is not None:kwargs['task_type']=kind
        task=registry[name](**kwargs);task.solve();independent_check(name,task)
