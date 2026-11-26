using DelimitedFiles
include(joinpath(@__DIR__,"../basin_refinement/refine.jl"))

include("fault_stage.jl")

function advance(stage,initial,duration,sample_step)
    count = ceil(Int,duration/sample_step)
    trace = Matrix{Float64}(undef,8,count)
    context = CallbackData(stage)
    state = copy(initial)
    status = GC.@preserve context begin
        ccall((:integrate,LIB), Cint,
              (Ptr{Cvoid},Ptr{Cvoid},Ptr{Float64},Cint,Cdouble,Cint,Cdouble,Cdouble,Cdouble,Ptr{Float64}),
              RHS_CALLBACK,pointer_from_objref(context),state,length(state),duration/count,count,
              1e-9,1e-11,0.005,trace)
    end
    @assert status==2
    state,trace
end

function screen()
    rows = readdlm(joinpath(REPO,"inputs/cases.csv"),',',String)
    row = only([Dict(rows[1,:].=>r) for r in eachrow(rows[2:end,:]) if r[1]=="C"])
    base = load_config(joinpath(REPO,"inputs",row["config"]),row)
    initial = vec(readdlm(joinpath(REPO,"results/C/pre_root.csv"),',',Float64))
    target = vec(readdlm(joinpath(REPO,"results/C/post_root.csv"),',',Float64))
    post = make_stage(base,"post")
    pre = make_stage(base,"pre")
    jobs = vcat([("duration",t,20.) for t in (0.005,0.02,0.04,0.05,0.06,0.08,0.10,0.12,0.13,0.14,0.145,0.15,0.16,0.18,0.2)],
                [("conductance",.15,g) for g in (0.,0.5,1.,2.,3.,4.,5.,6.,8.,10.,12.,15.)])
    jobs = [(name,t,g,4,0.) for (name,t,g) in jobs]
    if !isempty(ARGS)
        jobs = [(r[1],parse(Float64,r[2]),parse(Float64,r[3]),length(r)<4 ? 4 : parse(Int,r[4]), length(r)<5 ? 0. : parse(Float64,r[5]))
                for r in eachrow(readdlm(only(ARGS),',',String))]
    end
    output_lock = ReentrantLock()
    println("sweep,duration_s,fault_G_pu,fault_bus,fault_B_pu,classification,theta_rad,df_Hz,bus1,bus2,bus3,bus7")
    Threads.@threads :greedy for (name,duration,g,bus,b) in jobs
        c = Config(base.control,base.mp,base.taup,base.H,base.D1,base.D2,base.wd,
            base.machines,base.lines,base.G,base.B,g,base.fault_on,base.fault_on+duration)
        clearing,_ = advance(shunt_stage(pre,bus,g,b),initial,duration,.0005)
        _,trace = advance(post,clearing,1000.,.2)
        t = collect(0.:.2:1000.)
        states = [zeros(length(clearing)) for _ in t]
        states[1] = clearing
        for i in axes(trace,2)
            states[i+1][ANGLES] = trace[1:4,i]
            states[i+1][FREQS] = trace[5:8,i]
        end
        labels = [m[2] for m in classify(t,states,post,target)]
        lock(output_lock) do
            println(join((name,duration,g,bus,b,aggregate_label(labels),coordinates(clearing,post)...,labels...),","))
            flush(stdout)
        end
    end
end
if abspath(PROGRAM_FILE) == @__FILE__
    screen()
end
