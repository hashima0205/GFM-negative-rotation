using OrdinaryDiffEq, DelimitedFiles, TOML, SHA
const REPO = abspath(joinpath(@__DIR__, "../../../.."))
include(joinpath(REPO, "src/model.jl"))
using .GFMModel
import .GFMModel: voltage
include(joinpath(REPO, "src/analysis.jl"))

# Specialize the regularizer to its unchanged value from study.toml.
const REGULARIZER = Float64(STUDY["network"]["command_norm_regularizer"])
const DYNAMICS = joinpath(REPO,"src/dynamics.jl")
include_string(@__MODULE__,replace(read(DYNAMICS,String),
    "STUDY[\"network\"][\"command_norm_regularizer\"]"=>"REGULARIZER"),DYNAMICS)

function integrate(initial,stage,duration; step, strict)
    policy = STUDY["solver"]
    sample_times = sort!(unique!(vcat(collect(0.:step:duration),duration)))
    solver = solve(ODEProblem(rhs!,copy(initial),(0.,duration),stage),Rodas5P();
        reltol=policy[strict ? "strict_reltol" : "reltol"],
        abstol=policy[strict ? "strict_abstol" : "abstol"],
        dtmax=policy[strict ? "strict_dtmax_s" : "dtmax_s"],
        saveat=sample_times,save_everystep=false,dense=false,maxiters=policy["maxiters"])
    @assert string(solver.retcode)=="Success"
    solver
end

function write_trace(path, sweep, duration, conductance, initial, fault, post, config)
    open(path,"w") do io
        fields = vcat(["sweep","duration_s","fault_G_pu","t_post_s","stage"],
                      ["theta_rad","df_Hz"],["b$(b)_delta_rad" for b in BUS],
                      ["b$(b)_df_Hz" for b in BUS])
        println(io,join(fields,","))
        for (stage,solver,offset) in (("fault",fault,-duration),("post",post,0.))
            for (t,state) in zip(solver.t, solver.u)
                angles = state[stateindices(:angle)]
                frequency = [internal_frequency(state,config,j) for j in eachindex(BUS)]
                println(io,join((sweep,duration,conductance,t+offset,stage,
                    coordinates(state,solver.prob.p)...,angles...,frequency...),","))
            end
        end
    end
end

function main()
    jobfile,folder = ARGS
    mkpath(folder)
    rows = readdlm(joinpath(REPO,"inputs/cases.csv"),',',String)
    row = only([Dict(rows[1,:].=>r) for r in eachrow(rows[2:end,:]) if r[1]=="C"])
    base = load_config(joinpath(REPO,"inputs",row["config"]),row)
    initial = vec(readdlm(joinpath(REPO,"results/C/pre_root.csv"),',',Float64))
    target = vec(readdlm(joinpath(REPO,"results/C/post_root.csv"),',',Float64))
    post_stage = make_stage(base,"post")
    pre_stage = make_stage(base,"pre")
    seed_residual = similar(initial)
    GFMModel.rhs!(seed_residual,initial,pre_stage,0.)
    @assert maximum(abs,seed_residual)<1e-8

    summary = joinpath(folder,"summary.csv")
    println("Starting ",jobfile)
    jobs = readdlm(jobfile,',',String)
    output_lock = ReentrantLock()
    open(summary,"w") do io
        println(io,"sweep,duration_s,fault_G_pu,strict,classification,clearing_theta_rad,clearing_df_Hz,bus1,bus2,bus3,bus7,turns1,turns2,turns3,turns7,tail_df1_Hz,tail_df2_Hz,tail_df3_Hz,tail_df7_Hz")
        Threads.@threads :greedy for job in eachrow(jobs)
            sweep,t,g,accuracy,save = job
            duration,conductance = parse.(Float64,(t,g))
            strict = accuracy=="strict"
            c = Config(base.control,base.mp,base.taup,base.H,base.D1,base.D2,base.wd,
                base.machines,base.lines,base.G,base.B,conductance,base.fault_on,base.fault_on+duration)
            trial_post = make_stage(c,"post")
            @assert trial_post.Y==post_stage.Y && trial_post.W==post_stage.W && trial_post.v0==post_stage.v0
            fault = integrate(initial,make_stage(c,"fault"),duration;step=0.0005,strict)
            clearing = fault.u[end]
            original,optimized = similar(initial),similar(initial)
            GFMModel.rhs!(original,clearing,trial_post,0.)
            rhs!(optimized,clearing,post_stage,0.)
            @assert original==optimized

            post = integrate(clearing,post_stage,1000.;step=0.02,strict)
            @assert post.u[1]==clearing
            machines = classify(post.t, post.u, post_stage, target)
            labels = [m[2] for m in machines]
            label = aggregate_label(labels)
            if save=="trace"
                name = "trace_$(sweep)_$(t)_$(g)_$(accuracy).csv"
                write_trace(joinpath(folder,name),sweep,duration,conductance,initial,fault,post,base)
            end
            lock(output_lock) do
                line = join((sweep,duration,conductance,strict,label,
                    coordinates(clearing,post_stage)...,labels...,
                    (m[3] for m in machines)...,(m[4] for m in machines)...),",")
                println(io,line)
                flush(io)
                println(join((sweep,duration,conductance,label),","))
                flush(stdout)
            end
        end
    end
end
main()
