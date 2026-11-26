using DelimitedFiles, TOML
const REPO = abspath(joinpath(@__DIR__, "../../../.."))
include(joinpath(REPO,"src/model.jl"))
using .GFMModel
include(joinpath(REPO,"src/analysis.jl"))
import .GFMModel: voltage

# Same RHS as the pinned Git revision, with a typed value in the hot loop.
const REGULARIZER = Float64(STUDY["network"]["command_norm_regularizer"])
const DYNAMICS = joinpath(REPO,"src/dynamics.jl")
include_string(@__MODULE__,replace(read(DYNAMICS,String),
    "STUDY[\"network\"][\"command_norm_regularizer\"]"=>"REGULARIZER"),DYNAMICS)

struct PointerState <: AbstractVector{Float64}
    address::Ptr{Float64}
end
Base.getindex(a::PointerState,i::Int) = unsafe_load(a.address,i)
Base.setindex!(a::PointerState,v,i::Int) = unsafe_store!(a.address,v,i)

mutable struct CallbackData
    stage::Stage
end
function callback(time::Cdouble,u::Ptr{Cdouble},du::Ptr{Cdouble},data::Ptr{Cvoid})::Cint
    context = unsafe_pointer_to_objref(data)::CallbackData
    rhs!(PointerState(du),PointerState(u),context.stage,time)
    return 0
end
const RHS_CALLBACK = @cfunction(callback,Cint,(Cdouble,Ptr{Cdouble},Ptr{Cdouble},Ptr{Cvoid}))
const LIB = joinpath(REPO, "outputs/paper_figures/fault_basin/libintegrate.so")
const LABELS = Dict(
    "recovery"=>0,"recovery_after_slip"=>1,"negative_running"=>2,
    "positive_running"=>3,"unresolved"=>4,"numerical_failure"=>5)
const ANGLES = stateindices(:angle)
const FREQS = stateindices(:frequency)

function run_point(stage,target,theta,df,horizon,tol)
    initial = frozen_section(target,stage,theta,df)
    a,f = coordinates(initial,stage)
    @assert abs(a-theta)<1e-11 && abs(f-df)<1e-11
    original, optimized = similar(initial), similar(initial)
    GFMModel.rhs!(original,initial,stage,0.)
    rhs!(optimized,initial,stage,0.)
    @assert original == optimized
    step = 0.2
    samples = round(Int,horizon/step)
    trace = Matrix{Float64}(undef,8,samples)
    context = CallbackData(stage)
    u = copy(initial)
    ret = GC.@preserve context begin
        ccall((:integrate,LIB), Cint,
            (Ptr{Cvoid},Ptr{Cvoid},Ptr{Float64},Cint,Cdouble,Cint,Cdouble,Cdouble,Cdouble,Ptr{Float64}),
            RHS_CALLBACK,pointer_from_objref(context),u,length(u),step,samples,tol,tol/100,0.05,trace)
    end
    ret==2 || return 5,fill(5,4),fill(NaN,4)
    states = [zeros(length(u)) for _ in 0:samples]
    states[1] = initial
    for i in 1:samples
        states[i+1][ANGLES] = trace[1:4,i]
        states[i+1][FREQS] = trace[5:8,i]
    end
    machines = classify(collect(range(0.;step,length=samples+1)),states,stage,target)
    labels = [m[2] for m in machines]
    LABELS[aggregate_label(labels)],[LABELS[label] for label in labels],[m[3] for m in machines]
end

function main()
    jobfile,output,h,tolerance = ARGS
    horizon,tol = parse.(Float64,(h,tolerance))
    case_rows = readdlm(joinpath(REPO,"inputs/cases.csv"),',',String)
    contexts = Dict()
    for row in eachrow(case_rows[2:end,:])
        c = load_config(joinpath(REPO,"inputs",row[end]),Dict(case_rows[1,:].=>row))
        target = vec(readdlm(joinpath(REPO,"results",row[1],"post_root.csv"),',',Float64))
        contexts[row[1]] = (make_stage(c,"post"),target)
    end
    jobs = readdlm(jobfile,',',String)
    output_lock = ReentrantLock()
    open(output,"a") do io
        Threads.@threads :greedy for row in eachrow(jobs)
            case, angle, df = row
            t = time()
            result,labels,turns = run_point(contexts[case]...,parse(Float64,angle),parse(Float64,df),horizon,tol)
            lock(output_lock) do
                println(io,join((case,angle,df,horizon,tol,result,labels...,turns...,round(time()-t;digits=3)),','))
                flush(io)
            end
        end
    end
end
if abspath(PROGRAM_FILE) == @__FILE__
    main()
end
